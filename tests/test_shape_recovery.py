import unittest
from research.shape_recovery import choose
class Tests(unittest.TestCase):
    def test_margin(self):
        self.assertIsNone(choose([]))
        self.assertIsNone(choose([("a",5,0),("b",19,0)]))
        self.assertEqual(choose([("b",20,0),("a",5,0)]),("a",5,0))
        self.assertEqual(choose([("a",60,3)]),("a",60,3))
