import unittest
from datetime import date
from mobility.operational_evidence import evidence
class OperationalEvidenceTests(unittest.TestCase):
    def test_totals(self):
        r=evidence()
        self.assertEqual(r["totals"],{"rows":222870,"intervals":123111,"over_20_min":31074,"under_2_min":11619})
        self.assertEqual(r["kind"],"historical")
        self.assertEqual(len(r["days"]),3)
    def test_day(self):
        r=evidence(date(2026,11,14))
        self.assertEqual(r["totals"]["intervals"],43050)
        self.assertEqual(evidence(date(2026,11,28))["days"],[])
    def test_snapshot_immutable(self):
        r=evidence();r["days"][0]["rows"]=0
        self.assertEqual(evidence()["days"][0]["rows"],73044)
try:
    from fastapi.testclient import TestClient
    from main import app
except (ImportError,RuntimeError):
    TestClient=None
@unittest.skipIf(TestClient is None,"HTTP test dependencies missing")
class OperationsHTTPTests(unittest.TestCase):
    def test_http(self):
        with TestClient(app) as c:
            self.assertEqual(c.get("/v1/operations/evidence").json()["totals"]["rows"],222870)
            self.assertEqual(c.get("/v1/operations/evidence?day=2026-11-14").json()["totals"]["intervals"],43050)
            self.assertEqual(c.get("/v1/operations/evidence?day=2026-11-28").status_code,404)
            self.assertEqual(c.get("/v1/operations/evidence?day=bad").status_code,422)
