import unittest
from research.urban_sources import summarize
class TestUrban(unittest.TestCase):
    def test_api_error(self):
        with self.assertRaises(ValueError): summarize({"error":{"code":400}})
    def test_catalog(self):
        p=summarize({"success":True,"result":{"count":1,"results":[{"name":"a","title":"A","resources":[{"format":"CSV"}]}]}})
        self.assertEqual(p["datasets"][0]["formats"],["CSV"])
