import unittest
from research.api_performance import summarize
class TestPerformance(unittest.TestCase):
    def test_empty_not_success(self):
        p=summarize([{"id":"x","state":"empty","http_status":200,"elapsed_ms":10},{"id":"x","state":"data","http_status":200,"elapsed_ms":20}])["x"]
        self.assertEqual(p["http_200"],2)
        self.assertEqual(p["data_or_metadata"],1)
        self.assertEqual(p["median_ms"],15)
