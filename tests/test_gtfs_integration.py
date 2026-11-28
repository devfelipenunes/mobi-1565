import unittest
from research.gtfs_integration import match, rt_report
from google.transit import gtfs_realtime_pb2
class TestJoin(unittest.TestCase):
    def test_missing_distinct(self):
        self.assertEqual(match(["a","b","",None],{"a"}),{"total":4,"present":2,"exact_match":1})
    def test_feed(self):
        f=gtfs_realtime_pb2.FeedMessage();f.header.gtfs_realtime_version="2.0";f.header.timestamp=100
        e=f.entity.add();e.id="x";e.vehicle.vehicle.id="v";e.vehicle.trip.route_id="r"
        p,ids=rt_report(f.SerializeToString(),{"route":{"r"},"trip":set()},110)
        self.assertEqual(p["route"]["exact_match"],1);self.assertEqual(ids,{"v"});self.assertEqual(p["feed_age_seconds"],10)
