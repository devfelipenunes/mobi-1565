"""Full-population reconciliation across independently materialized V1 assets."""
from collections import Counter
from datetime import datetime
import unittest
from fastapi.testclient import TestClient
from main import app
from mobility.investigation import _catalog, page
from mobility.cco_operational_detail import asset
from mobility.cco_geometry import geometry
from mobility.capability_evidence import capability_evidence

class EvidenceReconciliationTests(unittest.TestCase):
    def test_full_catalog_and_rankings_reconcile(self):
        catalog, items, episodes = _catalog()
        details = asset()["line_metrics"]
        key = lambda r: (r["date"], r["line"], str(r.get("direction_id", r.get("direction"))))
        counts = Counter(key(row) for row in items.values())
        dual = Counter(key(row) for row in items.values() if row["dual_reference"])
        detail_by_key = {key(row): row for row in details}
        rank_by_key = {key(row): row for row in catalog["rankings"]}
        self.assertEqual(len(rank_by_key), len(catalog["rankings"]))
        self.assertTrue(set(counts) <= set(detail_by_key))
        for k, row in detail_by_key.items():
            self.assertEqual(row["long"], counts[k], k)
            self.assertEqual(k in rank_by_key, row["eligible"] >= 20, k)
            if k in rank_by_key:
                rank = rank_by_key[k]
                self.assertEqual(rank["eligible_intervals"], row["eligible"], k)
                self.assertEqual(rank["nominal_long"], counts[k], k)
                self.assertEqual(rank["dual_long"], dual[k], k)
                self.assertAlmostEqual(rank["nominal_long_rate"], counts[k]/row["eligible"], places=6)
        for day in capability_evidence()["days"]:
            selected = [r for r in items.values() if r["date"] == day["date"]]
            self.assertEqual(len(selected), day["episodes"]["long"]["raw_observations"])
            self.assertEqual(len([e for e in episodes.values() if e["date"] == day["date"] and e["kind"] == "nominal_long"]), day["episodes"]["long"]["candidate_components"])

    def test_every_candidate_is_temporally_and_geographically_traceable(self):
        _, items, _ = _catalog()
        coords = geometry()["coordinates"]
        for row in items.values():
            start = datetime.fromisoformat(row["start_utc"])
            end = datetime.fromisoformat(row["end_utc"])
            self.assertIsNotNone(start.utcoffset())
            self.assertIsNotNone(end.utcoffset())
            self.assertAlmostEqual((end-start).total_seconds(), row["interval_s"], places=5)
            self.assertGreater(row["interval_s"], 2*row["nominal_s"])
            self.assertAlmostEqual(row["ratio"], row["interval_s"]/row["nominal_s"], places=4)
            self.assertIn(row["stop_id"], coords)
            self.assertRegex(row["source_sha256"], r"^[a-f0-9]{64}$")

    def test_http_unsupported_day_is_not_empty_evidence(self):
        prefix = "/v1/operations/investigations/"
        with TestClient(app) as client:
            for collection in ("candidates", "episodes", "rankings"):
                with self.subTest(collection=collection):
                    bad = client.get(prefix+collection+"?day=2026-11-28")
                    self.assertEqual(bad.status_code, 400)
                    malformed = client.get(prefix+collection+"?day=not-a-date")
                    self.assertEqual(malformed.status_code, 422)
                    valid = client.get(prefix+collection+"?day=2026-11-21&line=no-such-line")
                    self.assertEqual(valid.status_code, 200)
                    self.assertEqual(valid.json()["total"], 0)
                    self.assertEqual(valid.json()["reference_coverage"]["days"], ["2026-11-21"])
