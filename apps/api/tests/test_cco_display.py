import unittest
from mobility.cco_display import network,positions,network_asset,positions_asset
class Tests(unittest.TestCase):
    def test_network(self):
        n=network("","");self.assertEqual(n["total"],961);self.assertEqual(n["route_count"],494)
        self.assertGreater(network("483","")["total"],0);self.assertLess(network("483","")["total"],961)
    def test_positions(self):
        self.assertEqual(len(positions_asset()["frames"]),18)
        p=positions(0,"");self.assertEqual(p["total"],2768)
        self.assertTrue(all(set(x)<=set(("id","longitude","latitude","mode")) for x in p["points"]))
        self.assertEqual(positions(17,"")["total"],2744)
