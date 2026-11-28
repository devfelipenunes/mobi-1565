import unittest
from fastapi.testclient import TestClient
from main import app
class Tests(unittest.TestCase):
    def setUp(self):self.c=TestClient(app)
    def test_overview(self):
        d=self.c.get("/v1/operations/analytics/overview").json();self.assertEqual(sum(x["long"] for x in d["rows"]),4274);self.assertEqual(sum(x["short"] for x in d["rows"]),10954);self.assertEqual(sum(x["short_components"] for x in d["rows"]),2105);self.assertIsNone(d["rows"][0]["dual"])
        self.assertEqual(self.c.get("/v1/operations/analytics/overview?day=2026-11-01").status_code,400)
    def test_recurrence(self):
        d=self.c.get("/v1/operations/analytics/recurrence?line=483").json()
        self.assertTrue(d["items"]);self.assertTrue(all(x["line"]=="483" and x["positive_days"]<=x["comparable_days"]<=3 for x in d["items"]))
        for x in d["items"]:self.assertEqual(sum(y["eligible"] for y in x["daily"]),x["eligible"])
    def test_hotspots(self):
        d=self.c.get("/v1/operations/analytics/hotspots").json();self.assertEqual(d["observations"],4274);self.assertEqual(d["scope"],"candidate_count_only_approximate_1km_grid");self.assertLessEqual(len(d["items"]),25)
    def test_quality_and_link(self):
        self.assertEqual(self.c.get("/v1/operations/analytics/quality").json()["telemetry"]["total"],120)
        d=self.c.get("/v1/operations/analytics/operator-links?line=804").json();self.assertEqual(d["reconciliation"],"not_comparable");self.assertEqual(d["consortia"],["GTU"])
