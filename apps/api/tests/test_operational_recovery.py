import sqlite3
import tempfile
import unittest
from datetime import datetime,timezone,timedelta
from pathlib import Path
from mobility.operational_ingest import open_store,persist,stamp,collect_minute
from mobility.operational_recovery import plan,minute_summary
from mobility.adapters.http import FeedUnavailable

NOW=datetime(2026,11,28,18,30,tzinfo=timezone.utc)
TARGET=NOW-timedelta(minutes=3)
class TestRecovery(unittest.TestCase):
    def setUp(self):
        self.d=tempfile.TemporaryDirectory()
        self.db=open_store(Path(self.d.name)/"pilot.sqlite")
    def tearDown(self):
        self.db.close();self.d.cleanup()
    def result(self,minute=TARGET,collected=NOW,state="observed",rows=None):
        return dict(mode="bus",minute=stamp(minute),collected=stamp(collected),state=state,pages=1,received=1 if rows else 0,rejected=0,providers={},rows=rows or {})
    def test_restart_and_retry_bounds(self):
        self.assertEqual(plan(self.db,"bus",NOW,lookback=3,budget=2),(TARGET,TARGET-timedelta(minutes=1)))
        persist(self.db,self.result(state="pending"))
        self.assertNotIn(TARGET,plan(self.db,"bus",NOW,lookback=3,budget=3))
        later=NOW+timedelta(minutes=2)
        self.assertIn(TARGET,plan(self.db,"bus",later,lookback=3,budget=3))
        for i in (2,4):persist(self.db,self.result(collected=NOW+timedelta(minutes=i),state="pending"))
        self.assertNotIn(TARGET,plan(self.db,"bus",NOW+timedelta(minutes=6),lookback=10,budget=3))
    def test_rate_limit_global(self):
        class Reader:
            def read(self,url):raise FeedUnavailable("HTTP 429")
        result=collect_minute(Reader(),"bus",TARGET,b"x"*32,lambda:NOW)
        self.assertEqual(result["state"],"rate_limited")
        persist(self.db,result)
        self.assertEqual(plan(self.db,"brt",NOW+timedelta(minutes=4)),())
        self.assertTrue(plan(self.db,"brt",NOW+timedelta(minutes=5)))
    def test_receipt_causality(self):
        persist(self.db,self.result(rows={"fp":(stamp(TARGET),"{}")}))
        start=TARGET
        end=TARGET+timedelta(minutes=1)
        before=minute_summary(self.db,"bus",start,end,NOW-timedelta(seconds=1))
        after=minute_summary(self.db,"bus",start,end,NOW)
        self.assertEqual(before["frames"][0]["state"],"not_collected")
        self.assertIsNone(before["frames"][0]["unique_observations"])
        self.assertEqual(after["frames"][0]["unique_observations"],1)
        self.assertFalse(after["coverage_verified"])
    def test_legacy_migration(self):
        path=Path(self.d.name)/"legacy.sqlite"
        with sqlite3.connect(path) as d:
            d.execute("CREATE TABLE observations (mode TEXT,minute TEXT,fingerprint TEXT,observed TEXT,payload TEXT,PRIMARY KEY(mode,fingerprint))")
            d.execute("INSERT INTO observations VALUES (?,?,?,?,?)",("bus",stamp(TARGET),"legacy",stamp(TARGET),"{}"))
        d=open_store(path)
        try:self.assertIsNone(d.execute("SELECT first_collected FROM observations").fetchone()[0])
        finally:d.close()
