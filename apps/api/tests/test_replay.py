import unittest
from datetime import datetime, timedelta, timezone
from mobility.domain import GeoPoint, Provenance, SourceRef, StationAvailability
from mobility.replay import as_of
from mobility.spatial_index import within_radius

class ReplayTests(unittest.TestCase):
    def test_no_future_or_late_data(self):
        t = datetime(2026, 11, 28, tzinfo=timezone.utc)
        d = timedelta(seconds=1)
        def obs(name, observed, received):
            return StationAvailability(SourceRef("test", name), 0, 1, Provenance("test", observed, received))
        first = obs("first", t-2*d, t-d)
        second = obs("second", t-d, t)
        late = obs("late", t-d, t+d)
        future = obs("future", t+d, t)
        unknown = obs("unknown", None, t)
        self.assertEqual(as_of([future, second, late, unknown, first], t), (first, second))

    def test_radius_sorted(self):
        p = GeoPoint(-22.9, -43.2)
        near = SourceRef("test", "near")
        far = SourceRef("test", "far")
        self.assertEqual(within_radius(p, [(far, GeoPoint(-23, -43.2)), (near, p)], 100), ((near, 0),))
        with self.assertRaises(ValueError):
            within_radius(p, [], -1)
