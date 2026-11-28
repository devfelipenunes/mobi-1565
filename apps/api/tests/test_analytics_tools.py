import unittest
from datetime import datetime,timezone,timedelta
from mobility.analytics import intervals_seconds,window_counts,inside_bbox
from mobility.agent_tools import proximity_tool,interval_tool
from mobility.domain import GeoPoint,SourceRef,Mode,Provenance,VehiclePosition

class Tests(unittest.TestCase):
    def test_intervals_and_buckets(self):
        t=datetime(2026,11,28,tzinfo=timezone.utc)
        u=t+timedelta(seconds=60)
        self.assertEqual(intervals_seconds([u,t,t]),(60,))
        self.assertEqual(window_counts([t,u],t,u,30),{0:1})
        self.assertEqual(interval_tool([t,u],t)["intervals_s"],())
    def test_bounds(self):
        self.assertTrue(inside_bbox(GeoPoint(0,179),170,-10,-170,10))
        self.assertFalse(inside_bbox(GeoPoint(0,0),170,-10,-170,10))
        with self.assertRaises(ValueError): inside_bbox(GeoPoint(0,0),0,2,3,1)
    def test_proximity_no_future(self):
        t=datetime(2026,11,28,tzinfo=timezone.utc)
        ref=SourceRef("test","1")
        a=VehiclePosition(ref,Mode.BUS,GeoPoint(0,0),Provenance("test",t,t))
        b=VehiclePosition(ref,Mode.BUS,GeoPoint(0,1),Provenance("test",t,t+timedelta(seconds=1)))
        result=proximity_tool(GeoPoint(0,0),[a,b],t)
        self.assertEqual(result["matches"][0]["distance_m"],0)
        self.assertEqual(result["evidence"].sample_count,1)
