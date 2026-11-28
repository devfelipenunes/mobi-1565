import unittest
from research.investigation_catalog import candidate
class Tests(unittest.TestCase):
    def test_context(self):
        k=("006","shape","stop","2");ref=("trip",0,5000,300,"0")
        self.assertIsNone(candidate("07",k,ref,0,600,[]))
        x=candidate("14",k,ref,0,1800,[500,500,500])
        self.assertTrue(x["dual_reference"])
        self.assertEqual(x["line"],"006")
        self.assertEqual(x["ratio"],6)
        self.assertNotIn("vehicle_id",x)
        self.assertFalse(candidate("07",k,ref,0,1800,[])["dual_reference"])
        self.assertEqual(x["id"],candidate("14",k,ref,0,1800,[500,500,500])["id"])
