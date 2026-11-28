import tempfile,unittest
from datetime import datetime,timezone
from pathlib import Path
from google.transit import gtfs_realtime_pb2 as pb
from mobility.operational_gtfs import normalize,collect
from mobility.operational_ingest import open_store,bind_source
NOW=datetime(2026,11,28,18,30,tzinfo=timezone.utc)
class TestGTFS(unittest.TestCase):
    def feed(self):
        f=pb.FeedMessage();f.header.gtfs_realtime_version="2.0"
        for i,route in enumerate(("r","wrong")):
            e=f.entity.add();e.id=str(i);v=e.vehicle
            v.vehicle.id="raw-"+str(i);v.timestamp=int(NOW.timestamp())-10
            v.position.latitude=-22.9;v.position.longitude=-43.2
            v.trip.trip_id="t";v.trip.route_id=route;v.trip.direction_id=0
        return f.SerializeToString()
    def test_exact_and_conflict(self):
        rows,c=normalize(self.feed(),{"t":("r",0,"shape","301")},b"x"*32,NOW)
        self.assertEqual(c,{"received":2,"matched_trip":1,"unmatched_trip":1})
        self.assertNotIn("raw-",str(rows))
    def test_source_isolation(self):
        with tempfile.TemporaryDirectory() as d:
            db=open_store(Path(d)/"gtfs.sqlite")
            try:
                for _ in range(2):collect(db,self.feed(),{"t":("r",0,"shape","301")},b"x"*32,NOW)
                self.assertEqual(db.execute("SELECT count(*) FROM observations").fetchone()[0],2)
                with self.assertRaises(ValueError):bind_source(db,"its")
            finally:db.close()

    def test_latest_receipt_preserves_repeated_observations_and_scope(self):
        from datetime import timedelta
        from mobility.recent_positions import project
        from mobility.operational_ingest import persist,stamp,minute_of
        with tempfile.TemporaryDirectory() as d:
            db=open_store(Path(d)/"gtfs.sqlite")
            try:
                trips={"t":("r",0,"shape","301")};later=NOW+timedelta(seconds=60)
                collect(db,self.feed(),trips,b"x"*32,NOW);collect(db,self.feed(),trips,b"x"*32,later)
                self.assertEqual(db.execute("SELECT count(*) FROM observations").fetchone()[0],2)
                v=project(db,later);self.assertEqual(v["total"],2);self.assertEqual(v["matched_total"],1);self.assertEqual(v["received_at"],stamp(later));self.assertNotIn("vehicle_token",str(v));self.assertNotIn("raw-",str(v))
                self.assertEqual(project(db,later,"301","0")["total"],1);self.assertEqual(project(db,later,"301","1")["state"],"no_match")
                self.assertEqual(project(db,later+timedelta(seconds=121))["state"],"no_recent_observations")
                self.assertEqual(project(db,later+timedelta(seconds=181))["state"],"stale")
                failed=later+timedelta(seconds=61)
                persist(db,{"mode":"bus","minute":stamp(minute_of(failed)),"collected":stamp(failed),"state":"rate_limited","pages":0,"received":0,"rejected":0,"providers":{},"rows":{}})
                v=project(db,failed);self.assertEqual(v["state"],"unavailable");self.assertIsNone(v["total"]);self.assertEqual(v["points"],[])
            finally:db.close()
