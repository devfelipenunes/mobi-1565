import unittest
from unittest.mock import patch
try:
    from fastapi.testclient import TestClient
    from main import app
except (ImportError,RuntimeError):
    TestClient=None
@unittest.skipIf(TestClient is None,"HTTP test dependencies unavailable")
class Tests(unittest.TestCase):
    def test_catalog_and_gate(self):
        with TestClient(app) as c,patch.dict("os.environ",{"MOBILITY_LIVE_SAMPLE_ENABLED":"0"}):
            self.assertEqual(len(c.get("/v1/sources").json()["sources"]),8)
            self.assertEqual(c.get("/v1/bicycles/sample").status_code,503)
            self.assertEqual(c.get("/v1/bicycles/sample?limit=1000").status_code,422)
