import unittest
from research.bike_transfer import plan
class T(unittest.TestCase):
    def test_conservation(self):
        r=plan({"a":(10,10,0,0,0),"b":(0,10,10,0,1)},True,3,2)
        self.assertTrue(r["conserved"]);self.assertLessEqual(r["transferred"],3);self.assertEqual(r["empty_after"],0)
