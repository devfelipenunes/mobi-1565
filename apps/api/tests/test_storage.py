import unittest
import tempfile
from pathlib import Path
from datetime import datetime,timedelta,timezone
from mobility.catalog import SOURCES,source_by_id
from mobility.storage import Snapshot,LocalSnapshots
try:
    import duckdb
except ImportError:
    duckdb=None

class CatalogTests(unittest.TestCase):
    def test_source_ids(self):
        self.assertEqual(len(SOURCES),len({s.id for s in SOURCES}))
        self.assertEqual(source_by_id("gtfs.bus").mode,"bus")
        with self.assertRaises(KeyError): source_by_id("unknown")

@unittest.skipIf(duckdb is None,"optional local analytics dependency")
class StorageTests(unittest.TestCase):
    def test_persistence_cutoff_and_parquet(self):
        t=datetime(2026,11,28,tzinfo=timezone.utc)
        old=Snapshot("its.bus",t,"data",'{"count":2}')
        new=Snapshot("its.bus",t+timedelta(seconds=1),"empty",'[]')
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"mobility.duckdb"
            parquet=Path(tmp)/"snapshots.parquet"
            with LocalSnapshots(db) as store:
                store.append([old,old,new])
                self.assertEqual(store.history("its.bus",t),(old,))
                store.export_parquet(parquet)
                with self.assertRaises(ValueError): store.export_parquet(parquet)
            with LocalSnapshots(db) as store:
                self.assertEqual(len(store.history("its.bus",new.captured_at)),2)
                self.assertEqual(store.connection.execute("SELECT count(*) FROM read_parquet(?)",[str(parquet)]).fetchone()[0],2)
    def test_invalid(self):
        t=datetime.now(timezone.utc)
        with self.assertRaises(ValueError): Snapshot("x",t,"data","null")
