import unittest
from research.gap_robustness import perturb
from research.multihypothesis_shape import advance,select
class Tests(unittest.TestCase):
    def test_receipt_perturbation(self):
        rows=[{"minuto_utc":str(i),"registros":[i]} for i in range(90)]
        loss=perturb(rows,"burst_loss");delay=perturb(rows,"burst_delay")
        self.assertEqual(sum(len(x["registros"]) for x in loss),80)
        self.assertEqual(sum(len(x["registros"]) for x in delay),90)
        self.assertEqual(delay[30]["registros"],[])
        self.assertEqual(delay[32]["registros"],[30])
        self.assertEqual(delay[40]["registros"],[38,40])
        self.assertEqual(rows[30]["registros"],[30])
    def test_hypotheses(self):
        a=advance([("a",5,100),("b",5,100)],{},0)
        self.assertIsNone(select(a,1))
        b=advance([("a",5,120),("b",5,0)],a,10)
        self.assertEqual(select(b,1),"a")
        self.assertIsNone(select({},1))
        self.assertEqual(advance([],b,10),{})
