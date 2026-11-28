import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi import FastAPI
try:
    from fastapi.testclient import TestClient
except (ImportError,RuntimeError):
    TestClient=None
from mobility.operational_ingest import open_store
from mobility.operational_live_routes import router

@unittest.skipIf(TestClient is None, "HTTP test dependencies missing; Query HTTP installs them")
class TestLiveRoutes(unittest.TestCase):
    def setUp(self):
        app=FastAPI()
        app.include_router(router)
        self.client=TestClient(app)
    def test_unconfigured(self):
        with patch.dict("os.environ",{"MOBILITY_OPERATIONAL_DB":""}):
            self.assertEqual(self.client.get("/v1/sources/freshness").status_code,503)
    def test_empty_store(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"pilot.sqlite"
            open_store(path).close()
            with patch.dict("os.environ",{"MOBILITY_OPERATIONAL_DB":str(path)}):
                r=self.client.get("/v1/sources/freshness")
                self.assertEqual(r.status_code,200)
                self.assertFalse(r.json()["coverage_verified"])
                self.assertEqual([x["state"] for x in r.json()["sources"]],["not_collected"]*3)
    def test_missing_store(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.dict("os.environ",{"MOBILITY_OPERATIONAL_DB":str(Path(d)/"missing.sqlite")}):
                self.assertEqual(self.client.get("/v1/sources/freshness").status_code,503)
