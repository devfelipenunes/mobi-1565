import unittest
from datetime import datetime, timedelta, timezone
from mobility.domain import GeoPoint, Provenance, SourceRef, StationAvailability, utc
from mobility.geospatial import distance_m
from mobility.temporal import in_window
from mobility.quality import freshness, Freshness
from mobility.ports import FeedResult, FeedState

class CoreTests(unittest.TestCase):
    def test_geo(self):
        p = GeoPoint(-22.9, -43.2)
        self.assertEqual(p.geojson()["coordinates"], [-43.2, -22.9])
        self.assertEqual(distance_m(p, p), 0)
        self.assertAlmostEqual(distance_m(GeoPoint(0, 0), GeoPoint(0, 1)), 111195, delta=5)
        self.assertLess(distance_m(GeoPoint(0, 179.9), GeoPoint(0, -179.9)), 23000)
        for lat, lon in [(91, 0), (0, 181), (float("nan"), 0)]:
            with self.assertRaises(ValueError):
                GeoPoint(lat, lon)

    def test_time_and_quality(self):
        now = datetime(2026, 11, 28, tzinfo=timezone.utc)
        self.assertEqual(freshness(Provenance("its", now, now), now, 60), Freshness.FRESH)
        self.assertEqual(freshness(Provenance("its", now-timedelta(seconds=61), now), now, 60), Freshness.STALE)
        self.assertEqual(freshness(Provenance("its", None, now), now, 60), Freshness.UNKNOWN)
        self.assertEqual(freshness(Provenance("its", now+timedelta(seconds=1), now), now, 60), Freshness.FUTURE)
        self.assertFalse(in_window(now, now-timedelta(seconds=1), now))
        with self.assertRaises(ValueError):
            utc(datetime(2026, 11, 28))
        with self.assertRaises(ValueError):
            in_window(now, now, now)

    def test_identity_and_availability(self):
        self.assertNotEqual(SourceRef("its", "001"), SourceRef("gtfs", "001"))
        now = datetime(2026, 11, 28, tzinfo=timezone.utc)
        p = Provenance("gbfs", now, now)
        self.assertIsNone(StationAvailability(SourceRef("gbfs", "001"), None, 0, p).bikes)
        with self.assertRaises(ValueError):
            StationAvailability(SourceRef("gbfs", "001"), -1, 0, p)

    def test_feed_states(self):
        self.assertNotEqual(FeedResult(FeedState.EMPTY), FeedResult(FeedState.UNAVAILABLE))
        with self.assertRaises(ValueError):
            FeedResult(FeedState.DATA)
        with self.assertRaises(ValueError):
            FeedResult(FeedState.INVALID, ("x",))

if __name__ == "__main__":
    unittest.main()
