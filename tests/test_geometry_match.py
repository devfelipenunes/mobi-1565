import unittest
from research.geometry_match import distance
class T(unittest.TestCase):
    def test_on_segment(self):
        self.assertAlmostEqual(distance((0,0),(0,-1),(0,1)),0)
    def test_degenerate(self):
        self.assertGreater(distance((0,0),(0,1),(0,1)),100000)
