import unittest
from mobility.cco_intelligence import line_profile,operator_summary,review_guidance,episode_guidance
from mobility.investigation import page
class Tests(unittest.TestCase):
    def test_profile(self):
        d=line_profile("483");self.assertEqual(len(d["groups"]),6)
        self.assertEqual(sum(x["candidates"] for x in d["groups"]),page("items",line="483")["total"])
    def test_operators(self):
        d=operator_summary();self.assertEqual(sum(x["records"] for x in d["items"]),2442)
        self.assertEqual(d["reconciliation"],"not_comparable")
    def test_guidance_and_priority(self):
        p=page("items",order="review");self.assertTrue(all(x["support"]=="dual_supported" for x in p["items"]))
        self.assertGreaterEqual(p["items"][0]["ratio"],p["items"][-1]["ratio"])
        d=review_guidance(p["items"][0]["id"]);self.assertEqual(d["conclusion"],"human_review_required")
        self.assertEqual(d["snapshot_sha256"],p["snapshot_sha256"])

    def test_episode_guidance(self):
        ep=page("episodes",kind="nominal_long")["items"][0]
        d=episode_guidance(ep["id"])
        self.assertEqual(d["id"],ep["id"]);self.assertEqual(sum(p["observation_count"] for p in d["points"]),ep["observations"])
        self.assertEqual(d["analysis_mode"],"deterministic");self.assertNotIn(ep["line"],d["nearby_lines"])
        self.assertEqual(d["hypotheses"][0]["level"],"investigate" if len(d["nearby_lines"])>=2 else "insufficient")
        self.assertEqual(d["hypotheses"][2]["level"],"unavailable")
