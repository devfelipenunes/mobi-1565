"""Finite demo contract: offline, no credentials or upstream polling."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from main import app
from mobility.static_routes import schedule, _schedule_version
from mobility.readiness import verify_minute_assets
from test_static_routes import fixture

class Tests(unittest.TestCase):
    def test_readiness_no_live_claim(self):
        with TestClient(app) as c:
            response = c.get("/ready")
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertEqual(data["scope"], "historical_demo")
            self.assertTrue(all(v == "ready" for v in data["checks"].values()))
            self.assertEqual(data["checks"]["minute_positions"], "ready")
            self.assertFalse(data["upstream_checked"])
            self.assertFalse(data["pilot_verified"])
            self.assertEqual(response.headers["cache-control"], "no-store")
            with patch("mobility.readiness.geometry", side_effect=ValueError("private path")):
                bad = c.get("/ready")
            self.assertEqual(bad.status_code, 503)
            self.assertEqual(bad.json()["checks"]["geometry"], "unavailable")
            self.assertNotIn("private path", bad.text)

    def test_minute_readiness_retries_and_preserves_legacy(self):
        verify_minute_assets.cache_clear()
        try:
            with patch("mobility.readiness.minute_segment") as loader:
                loader.side_effect = [None, None, ValueError("private segment"), None, None, None, None, None]
                with TestClient(app) as c:
                    bad = c.get("/ready")
                    self.assertEqual(bad.status_code, 503)
                    self.assertEqual(bad.json()["checks"]["minute_positions"], "unavailable")
                    self.assertNotIn("private segment", bad.text)
                    self.assertEqual(c.get("/v1/operations/display/positions?frame=0&line=301").status_code, 200)
                    self.assertEqual(c.get("/ready").status_code, 200)
                    self.assertEqual(c.get("/ready").status_code, 200)
                    self.assertEqual([call.args[0] for call in loader.call_args_list], [0, 1, 2, 0, 1, 2, 3, 4])
        finally:
            verify_minute_assets.cache_clear()

    def test_schedule_version_cache(self):
        _schedule_version.cache_clear()
        try:
            with tempfile.TemporaryDirectory() as root:
                path = Path(root) / "schedule.zip"
                path.write_bytes(fixture())
                with patch.dict(os.environ, {"MOBILITY_GTFS_PATH": str(path)}):
                    first = schedule()
                    self.assertIs(first, schedule())
                    replacement = Path(root) / "new.zip"
                    replacement.write_bytes(fixture())
                    replacement.replace(path)
                    self.assertIsNot(first, schedule())
                    path.unlink()
                    with TestClient(app) as c:
                        self.assertEqual(c.get("/v1/network/stops").status_code, 503)
        finally:
            _schedule_version.cache_clear()

    def test_http_demo_and_fail_closed(self):
        with TestClient(app) as c:
            for endpoint in (
                "/v1/operations/investigations",
                "/v1/operations/investigations/rankings?limit=1",
                "/v1/operations/analytics/overview",
                "/v1/operations/analytics/recurrence?limit=1",
                "/v1/operations/analytics/hotspots?limit=1",
                "/v1/operations/display/network?line=301",
                "/v1/operations/display/positions?frame=0&line=301",
                "/v1/operations/display/minute-positions?frame=0&line=301",
                "/v1/operations/display/minute-positions?frame=89&line=301",
                "/v1/operations/replay",
                "/v1/operations/episode-guidance?id=2ff8d9e21d68f93d0f3d9898",
                "/v1/operations/detail/lines?line=301",
                "/v1/operations/drilldown/coverage?line=301",
            ):
                with self.subTest(endpoint=endpoint):
                    response = c.get(endpoint)
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(len(response.headers["x-request-id"]), 32)
                    self.assertIsInstance(response.json(), dict)
            self.assertEqual(c.get("/v1/operations/display/minute-positions?frame=90").status_code, 422)
            self.assertEqual(c.get("/v1/operations/investigations/rankings?limit=101").status_code, 422)
            self.assertEqual(c.get("/v1/operations/analytics/overview?day=2000-01-01").status_code, 400)
            self.assertEqual(c.get("/v1/operations/episode-guidance?id=" + "0"*24).status_code, 404)
            with patch.dict(os.environ, {"MOBILITY_LIVE_SAMPLE_ENABLED":"0"}):
                self.assertEqual(c.get("/v1/vehicles/sample").status_code, 503)
                self.assertEqual(c.get("/v1/bicycles/sample").status_code, 503)

    def test_unexpected_error_request_id(self):
        with TestClient(app, raise_server_exceptions=False) as c:
            with patch("mobility.operational_routes.overview", side_effect=RuntimeError("private detail")):
                response = c.get("/v1/operations/investigations")
            self.assertEqual(response.status_code, 500)
            self.assertEqual(response.json()["request_id"], response.headers["x-request-id"])
            self.assertNotIn("private detail", response.text)
