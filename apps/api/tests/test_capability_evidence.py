import unittest
from mobility.capability_evidence import capability_evidence
class CapabilityTests(unittest.TestCase):
    def test_totals_and_denominators(self):
        r=capability_evidence()
        self.assertEqual(r["kind"],"historical_research_evidence")
        self.assertEqual(r["totals"],{"intervals":123111,"nominal_reference":102387,"dual_reference":62303,"dual_anomalous":1560,"dual_candidate_components":283,"comparable_supply_group_windows":20048,"scheduled_supply_group_windows":106566,"reference_arrivals":222870,"matched_arrivals":221541,"output_arrivals":232707,"drop20_matched":212727})
        for d in r["days"]:
            self.assertEqual(sum(d["nominal_reference"].values()),d["intervals"])
            self.assertLessEqual(sum(d["dual_reference"].values()),d["nominal_reference"]["valid"])
            s=d["supply"]["counts"]
            self.assertEqual(s["comparable_groups"]+s["insufficient_observed_group"]+s["ambiguous_groups"],s["scheduled_groups"])
            self.assertLessEqual(d["replay"]["matched"],d["replay"]["reference"])
        self.assertEqual(sum(r["recurrence"]["by_number_of_days"].values()),r["recurrence"]["comparable_groups"])
    def test_no_claims_and_immutability(self):
        r=capability_evidence()
        for k in ("financial","safety","demand"):self.assertTrue(r["capabilities"][k]["state"].startswith("blocked"))
        self.assertEqual(r["causal_prefix_checks"],20)
        r["days"][0]["intervals"]=0
        r["capabilities"]["financial"]["state"]="changed"
        self.assertEqual(capability_evidence()["days"][0]["intervals"],39969)
        self.assertTrue(capability_evidence()["capabilities"]["financial"]["state"].startswith("blocked"))
try:
    from fastapi.testclient import TestClient
    from main import app
except (ImportError,RuntimeError):
    TestClient=None
@unittest.skipIf(TestClient is None,"HTTP test dependencies missing")
class CapabilityHTTPTests(unittest.TestCase):
    def test_contract(self):
        with TestClient(app) as c:
            r=c.get("/v1/operations/capabilities")
            self.assertEqual(r.status_code,200)
            self.assertEqual(r.json(),capability_evidence())
