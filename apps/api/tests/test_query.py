import unittest
from datetime import datetime,timezone
from unittest.mock import patch
from mobility.query import vehicle_sample
from mobility.domain import GeoPoint,Mode,SourceRef,Provenance,VehiclePosition
from mobility.ports import FeedResult,FeedState
try:
    from fastapi.testclient import TestClient
    from main import app
except (ImportError,RuntimeError):
    TestClient=None

class QueryTests(unittest.TestCase):
    def test_normalized_geojson(self):
        now=datetime.now(timezone.utc)
        row=VehiclePosition(SourceRef("its","private-id"),Mode.BUS,GeoPoint(-22.9,-43.2),Provenance("its",now,now))
        with patch("mobility.query.ITSFeed") as feed:
            feed.return_value.read.return_value=FeedResult(FeedState.DATA,(row,),"next")
            r=vehicle_sample("bus",5)
        self.assertEqual(r["features"][0]["geometry"]["coordinates"],[-43.2,-22.9])
        self.assertTrue(r["has_more"])
        self.assertNotIn("private-id",str(r))
    @unittest.skipIf(TestClient is None,"HTTP smoke dependencies missing")
    def test_api_states(self):
        with TestClient(app) as c, patch.dict("os.environ",{"MOBILITY_LIVE_SAMPLE_ENABLED":"0"}):
            self.assertEqual(c.get("/v1/vehicles/sample").status_code,503)
            self.assertEqual(c.get("/v1/vehicles/sample?limit=999").status_code,422)
        with TestClient(app) as c, patch.dict("os.environ",{"MOBILITY_LIVE_SAMPLE_ENABLED":"1"}),patch("mobility.query_routes.vehicle_sample",return_value={"state":"unavailable","features":[]}):
            self.assertEqual(c.get("/v1/vehicles/sample").status_code,502)
