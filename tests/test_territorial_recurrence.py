import unittest
from research.territorial_recurrence import new,add,qualifies,rank,cell
class Tests(unittest.TestCase):
    def test_gate(self):
        v=new()
        for i in range(19):add(v,str(i%3),"006",i%2==0)
        self.assertFalse(qualifies(v))
        add(v,"0","006",False)
        self.assertTrue(qualifies(v))
        self.assertEqual(v["n"],20)
        self.assertEqual(v["long"],10)
    def test_order(self):
        self.assertEqual(rank({"a":{"n":20,"long":1},"b":{"n":40,"long":4}},1),{"b"})
        self.assertEqual(cell(-22.9,-43.2),cell(-22.9,-43.2))
