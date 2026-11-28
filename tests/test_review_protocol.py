import unittest
from research.review_protocol import choose,ident
class Tests(unittest.TestCase):
    def test_sampling(self):
        rows=[{"id":str(i)} for i in range(30)]
        self.assertEqual(choose(rows,12,"a"),choose(list(reversed(rows)),12,"a"))
        self.assertEqual(len(choose(rows[:5],12,"a")),5)
        self.assertNotEqual(ident(["review","1"]),ident(["control","1"]))
