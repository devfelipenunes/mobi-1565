import unittest
from mobility.cco_drilldown import data,short_case,territory,coverage
class Tests(unittest.TestCase):
    def test_drill(self):
        d,eps,members=data();self.assertEqual(sum(map(len,members.values())),10954);self.assertEqual(len(d["coordinates"]),2210)
        e=next(iter(eps.values()));x=short_case(e["id"],0);self.assertEqual(x["total"],e["observations"]);self.assertEqual(sum(p["observation_count"] for p in x["points"]),x["mapped_observations"])
        self.assertTrue(all(0<=r["gap_s"]<=300 for r in x["related_long"]))
    def test_territory(self):
        d=territory("2026-11-21",0);self.assertEqual(d["all_intervals"],33473)
        self.assertTrue(all(x["eligible"]>=20 and x["distinct_stops"]>=3 for x in d["items"]))
    def test_coverage(self):
        x=coverage("483");self.assertTrue(x["items"]);self.assertTrue(all(r["line"]=="483" for r in x["items"]))
