import unittest,json
from datetime import datetime,timezone,timedelta
from mobility.ingestion import collect,eligible_for_refresh
from mobility.ports import FeedResult,FeedState
from mobility.domain import Provenance,VehiclePosition,GeoPoint,SourceRef,Mode

class Tests(unittest.TestCase):
    def test_aggregate_only(self):
        t=datetime(2026,11,28,tzinfo=timezone.utc)
        v=VehiclePosition(SourceRef("its","not-persisted"),Mode.BUS,GeoPoint(0,0),Provenance("its",t,t))
        class Feed:
            def read(self):return FeedResult(FeedState.DATA,(v,),"next")
        s=collect("its.bus",Feed(),lambda:t)
        self.assertEqual(json.loads(s.payload)["count"],1)
        self.assertNotIn("not-persisted",s.payload)
        self.assertFalse(eligible_for_refresh(t,t+timedelta(seconds=5),60))
        self.assertTrue(eligible_for_refresh(t,t+timedelta(seconds=60),60))
