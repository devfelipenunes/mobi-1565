import unittest
from research.ranking_stability import top,jaccard,score
class RankingTests(unittest.TestCase):
    def test_ties(self):
        self.assertEqual(top({"b":.1,"a":.1,"c":.2},2),{"a","c"})
    def test_rate(self):
        self.assertEqual(score([1,2,3,4],2),.5)
        self.assertEqual(jaccard({"a","b"},{"b","c"}),1/3)
        self.assertIsNone(jaccard(set(),set()))
