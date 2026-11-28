import unittest
from research.data_cycles import ts,quant,intervals,seconds
class TestCycles(unittest.TestCase):
    def test_times(self):
        self.assertIsNone(ts("2026-11-21T13:00:00"))
        self.assertEqual(ts("2026-11-21T13:00:00Z"),ts("2026-11-21T10:00:00-03:00"))
        self.assertEqual(seconds("25:03:00"),90180)
    def test_distinct_vehicles(self):
        self.assertEqual(intervals({(1,"a"),(2,"a"),(4,"b"),(5,"c")}),[(2,4,2),(4,5,1)])
    def test_quantiles(self):
        self.assertEqual(quant([1,2,3,4])["p95"],4)
        self.assertIsNone(quant([]))
