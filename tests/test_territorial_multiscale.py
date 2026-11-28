import unittest
from research.territorial_multiscale import forward
class Tests(unittest.TestCase):
    def test_attrition(self):
        v=lambda n,l:{"n":n,"long":l,"stops":{"a","b","c"}}
        train={"a":v(30,10),"b":v(30,1)}
        held={"b":v(30,3),"new":v(30,20)}
        r=forward([train],held,20)
        self.assertEqual(r["top"]["train_groups"],2)
        self.assertEqual(r["top"]["heldout_comparable"],1)
        self.assertEqual(r["top"]["heldout_missing_or_insufficient"],1)
        self.assertEqual(r["heldout_new_eligible"],1)
        self.assertEqual(r["top"]["rate"],.1)
        self.assertIsNone(r["other"]["rate"])
