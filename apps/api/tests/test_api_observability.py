import unittest
from unittest.mock import patch
try:
    from fastapi.testclient import TestClient
    from main import app
except (ImportError, RuntimeError):
    TestClient = None
    app = None

@unittest.skipIf(TestClient is None, "HTTP smoke dependencies not installed")
class Tests(unittest.TestCase):
    def test_liveness_and_request_id(self):
        with TestClient(app) as c:
            a=c.get("/health")
            b=c.get("/health")
            self.assertEqual(a.status_code,200)
            self.assertFalse(a.json()["upstream_checked"])
            self.assertEqual(len(a.headers["x-request-id"]),32)
            self.assertNotEqual(a.headers["x-request-id"],b.headers["x-request-id"])
            self.assertEqual(c.get("/version").json()["api_version"],"0.1.0")
            self.assertEqual(c.get("/missing").status_code,404)
    def test_no_raw_query_in_logs(self):
        with TestClient(app) as c, patch("main.logger.info") as info:
            c.get("/health?private=not-for-logs")
            self.assertNotIn("not-for-logs",str(info.call_args))
