import unittest
from mobility.cco_operational_detail import asset,lines,short_episodes
class Tests(unittest.TestCase):
    def test_materialized(self):
        d=asset();self.assertEqual(len(d["line_metrics"]),1917);self.assertEqual(len(d["short_episodes"]),2105)
        self.assertEqual(sum(x["short"] for x in d["line_metrics"]),10954)
    def test_line_scope(self):
        p=lines("483","","",0,25);self.assertTrue(p["items"]);self.assertTrue(all(x["line"]=="483" for x in p["items"]))
    def test_short_page(self):
        p=short_episodes("","","",0,25);self.assertEqual(p["total"],2105);self.assertEqual(len(p["items"]),25)
        self.assertTrue(p["has_more"]);self.assertEqual(short_episodes("","","",2105,25)["items"],[])
