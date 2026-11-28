import unittest
from unittest.mock import patch
from fastapi import HTTPException
from mobility.operational_remote import authorize,remote_read

class TestBridge(unittest.TestCase):
    def test_default_local(self):
        with patch.dict("os.environ",{"MOBILITY_PILOT_READ_URL":"","MOBILITY_PILOT_READ_TOKEN":""}):
            authorize(None)
            self.assertIsNone(remote_read("freshness",{},"operational_source_status"))
    def test_auth_and_configuration(self):
        with patch.dict("os.environ",{"MOBILITY_PILOT_READ_TOKEN":"a"*32}):
            with self.assertRaises(HTTPException):authorize(None)
            authorize("Bearer "+"a"*32)
        with patch.dict("os.environ",{"MOBILITY_PILOT_READ_URL":"http://example.org","MOBILITY_PILOT_UPSTREAM_TOKEN":"a"*32}):
            with self.assertRaises(HTTPException):remote_read("freshness",{},"operational_source_status")
