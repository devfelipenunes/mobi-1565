import unittest
from mobility.closure_evidence import official_page,territorial_summary
class ClosureTests(unittest.TestCase):
    def test_official(self):
        r=official_page()
        self.assertEqual(r["totals"],{"planned":12405,"performed":7305,"records":2442})
        self.assertEqual(r["reconciliation"],"not_comparable")
        self.assertEqual(official_page(day="2026-11-07")["total"],0)
        self.assertTrue(all(x["service"]=="804" for x in official_page(line="804")["items"]))
        self.assertEqual(official_page(offset=100000)["items"],[])
        r["items"][0]["planned"]=-1
        self.assertGreaterEqual(official_page()["items"][0]["planned"],0)
    def test_territorial(self):
        d=territorial_summary()
        self.assertEqual(d["joined"],102387)
        self.assertEqual(d["cohorts"][0]["persistent"],149)
        for c in d["cohorts"]:
            self.assertEqual(c["common"],c["prior"]["groups"]+c["other"]["groups"])
try:
    from fastapi.testclient import TestClient
    from main import app
except (ImportError,RuntimeError):
    TestClient=None
@unittest.skipIf(TestClient is None,"HTTP deps missing")
class ClosureHTTPTests(unittest.TestCase):
    def test_http(self):
        with TestClient(app) as c:
            p="/v1/operations/"
            self.assertEqual(c.get(p+"official-departures").json()["totals"]["records"],2442)
            self.assertEqual(c.get(p+"official-departures?limit=101").status_code,422)
            self.assertEqual(c.get(p+"territorial-summary").json()["joined"],102387)
