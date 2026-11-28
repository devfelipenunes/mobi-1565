import unittest
from mobility.source_evidence import source_evidence
class SourceEvidenceTests(unittest.TestCase):
    def test_scope_and_counts(self):
        d=source_evidence()
        self.assertTrue(d["historical_only"])
        self.assertEqual(d["telemetry"]["total"],120)
        for p in d["telemetry"]["providers"]:
            for k in ("service","shape","trip","direction","planned_trip","hdop","signal","server_time","send_time"):
                self.assertTrue(0<=p[k]<=p["n"])
            self.assertLessEqual(p["delay_min"],p["delay_upper_median"])
            self.assertLessEqual(p["delay_upper_median"],p["delay_max"])
        o=d["official"]
        self.assertEqual(o["planned"],12405)
        self.assertEqual(o["performed"],7305)
        self.assertAlmostEqual(o["attendance_pct"],100*7305/12405)
        self.assertEqual(o["reconciliation"],"not_comparable")
        self.assertLess(o["end"],"2026-11-07")
    def test_immutable(self):
        d=source_evidence()
        d["official"]["rows"]=0
        self.assertEqual(source_evidence()["official"]["rows"],2442)
try:
    from fastapi.testclient import TestClient
    from main import app
except (ImportError,RuntimeError):
    TestClient=None
@unittest.skipIf(TestClient is None,"HTTP test dependencies missing")
class SourceHTTPTests(unittest.TestCase):
    def test_http(self):
        with TestClient(app) as c:
            self.assertEqual(c.get("/v1/operations/source-evidence").json(),source_evidence())
