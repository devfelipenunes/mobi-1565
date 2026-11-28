import os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
try:
    from fastapi.testclient import TestClient
    from main import app
    from mobility.sample_guard import sample_slot
except (ImportError,RuntimeError):
    TestClient=None

@unittest.skipIf(TestClient is None,"HTTP test dependencies unavailable")
class Tests(unittest.TestCase):
    def test_busy_and_recovery(self):
        with TestClient(app) as c,patch.dict(os.environ,{"MOBILITY_LIVE_SAMPLE_ENABLED":"1"}),patch("mobility.query_routes.vehicle_sample",return_value={"state":"empty","features":[]}):
            with sample_slot("its"):
                r=c.get("/v1/vehicles/sample")
                self.assertEqual(r.status_code,429)
                self.assertEqual(r.headers["retry-after"],"3")
            self.assertEqual(c.get("/v1/vehicles/sample").status_code,200)
            with self.assertRaises(RuntimeError):
                with sample_slot("its"):raise RuntimeError("fixture")
            self.assertEqual(c.get("/v1/vehicles/sample").status_code,200)
    def test_corrupt_zip(self):
        with tempfile.TemporaryDirectory() as tmp,TestClient(app) as c:
            p=Path(tmp)/"broken.zip";p.write_bytes(b"invalid")
            with patch.dict(os.environ,{"MOBILITY_GTFS_PATH":str(p)}):
                self.assertEqual(c.get("/v1/network/stops").status_code,503)
    def test_bike_upstream_failure(self):
        from mobility.adapters.http import FeedUnavailable
        with TestClient(app) as c,patch.dict(os.environ,{"MOBILITY_LIVE_SAMPLE_ENABLED":"1"}),patch("mobility.network_routes.bike_points",side_effect=FeedUnavailable()):
            self.assertEqual(c.get("/v1/bicycles/sample").status_code,502)
