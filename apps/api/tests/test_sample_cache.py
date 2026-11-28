import unittest
from mobility.sample_cache import SampleCache
class Tests(unittest.TestCase):
    def test_timestamp_and_expiry(self):
        t=[0];c=SampleCache(ttl=30,limit=2,clock=lambda:t[0]);r={"state":"data","features":[{"received_at":"original"}]}
        c.put("bus",r);r["features"][0]["received_at"]="changed"
        self.assertEqual(c.get("bus")["features"][0]["received_at"],"original")
        c.get("bus")["features"][0]["received_at"]="changed"
        self.assertEqual(c.get("bus")["features"][0]["received_at"],"original")
        t[0]=30;self.assertIsNone(c.get("bus"))
    def test_failures_and_limits(self):
        c=SampleCache(limit=2);c.put("bad",{"state":"unavailable"});self.assertIsNone(c.get("bad"))
        for k in ("bus","brt","tram"):c.put(k,{"state":"empty"})
        self.assertIsNone(c.get("bus"))
