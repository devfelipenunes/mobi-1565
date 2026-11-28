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
