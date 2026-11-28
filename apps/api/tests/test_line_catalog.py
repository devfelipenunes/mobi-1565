import unittest
from mobility.line_catalog import CATALOG,catalog_page
class CatalogTests(unittest.TestCase):
    def test_count_and_pagination(self):
        self.assertEqual(len(CATALOG["rows"]),494)
        first=catalog_page(0,25);next_page=catalog_page(25,25)
        self.assertEqual(first["total"],494)
        self.assertTrue(first["has_more"])
        self.assertFalse(set(x["id"] for x in first["items"]) & set(x["id"] for x in next_page["items"]))
        self.assertFalse(catalog_page(494,25)["has_more"])
        self.assertEqual(catalog_page(494,25)["items"],[])
        self.assertTrue(first["static"])
    def test_provenance(self):
        self.assertEqual(len(CATALOG["archive_sha256"]),64)
        self.assertTrue(CATALOG["captured_at"])
        self.assertEqual(len(set(r[0] for r in CATALOG["rows"])),494)
