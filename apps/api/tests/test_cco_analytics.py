import unittest
from fastapi import HTTPException
from main import app
from mobility.cco_analytics import overview,recurrence,hotspots,quality,operator_links
class Tests(unittest.TestCase):
    def test_overview(self):
        d=overview();self.assertEqual(sum(x["long"] for x in d["rows"]),4274);self.assertEqual(sum(x["short"] for x in d["rows"]),10954);self.assertEqual(sum(x["short_components"] for x in d["rows"]),2105);self.assertIsNone(d["rows"][0]["dual"])
        with self.assertRaises(HTTPException) as ctx:overview("2026-11-01")
        self.assertEqual(ctx.exception.status_code,400)
        self.assertEqual(len(overview("2026-11-21")["rows"]),1)
    def test_recurrence(self):
        d=recurrence("483","",0,25)
        self.assertTrue(d["items"]);self.assertTrue(all(x["line"]=="483" and x["positive_days"]<=x["comparable_days"]<=3 for x in d["items"]))
        for x in d["items"]:self.assertEqual(sum(y["eligible"] for y in x["daily"]),x["eligible"])
    def test_hotspots(self):
        d=hotspots("","","",0,25);self.assertEqual(d["observations"],4274);self.assertEqual(d["scope"],"candidate_count_only_approximate_1km_grid");self.assertLessEqual(len(d["items"]),25)
        d=hotspots("2026-11-07","","",0,25);self.assertEqual(d["observations"],1525)
    def test_quality_and_link(self):
        self.assertEqual(quality()["telemetry"]["total"],120)
        d=operator_links("804");self.assertEqual(d["reconciliation"],"not_comparable");self.assertEqual(d["consortia"],["GTU"])
    def test_registered_http_contract(self):
        paths=app.openapi()["paths"]
        for p in ("overview","recurrence","hotspots","quality","operator-links"):
            self.assertIn("get",paths["/v1/operations/analytics/"+p])
