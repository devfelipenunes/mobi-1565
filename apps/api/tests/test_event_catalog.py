import unittest
from mobility.event_catalog import event_page,event_detail
class EventCatalogTests(unittest.TestCase):
    def test_provenance_and_limits(self):
        r=event_page(0,20)
        self.assertEqual(r["total"],120)
        self.assertEqual(len(r["items"]),20)
        self.assertTrue(r["has_more"])
        e=r["items"][0]
        self.assertEqual(len(e["source_sha256"]),64)
        self.assertTrue(e["historical"])
        self.assertFalse(event_detail(e["id"])["investigation"]["public_notice_allowed"])
        self.assertIsNone(event_detail("missing"))
        self.assertEqual(event_page(120,20)["items"],[])
