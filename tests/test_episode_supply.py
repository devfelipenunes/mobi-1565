import unittest
from research.episode_supply import episodes
from research.open_interval_gate import Passage,classify
class Tests(unittest.TestCase):
    def test_episode_separation(self):
        def e(seq,start,end,pair=("a","b"),ctx=("006","shape","0")):return dict(seq=seq,start=start,end=end,pair=pair,context=ctx)
        xs=[e(1,0,1000),e(2,60,1060),e(3,120,1120),e(4,100,1100,("c","d")),e(2,4000,5000),e(2,60,1060,ctx=("006","shape","1"))]
        result=episodes(xs)
        self.assertEqual(len(result),4)
        self.assertEqual(max(x["stops"] for x in result),3)
        self.assertEqual(sum(x["observations"] for x in result),6)
        self.assertEqual(episodes(xs),episodes(xs))
    def test_causal_open(self):
        p=[Passage(0,20),Passage(590,720)]
        self.assertEqual(classify(600,p,300,True,True),"normal")
        self.assertEqual(classify(601,p,300,True,True),"candidate")
        self.assertEqual(classify(601,p,300,True,False),"indeterminate")
        self.assertEqual(classify(601,p,300,False,True),"indeterminate")
        self.assertEqual(classify(720,p,300,True,True),"normal")
        self.assertEqual(classify(720,[],300,True,True),"indeterminate")
        self.assertEqual(classify(720,p,None,True,True),"indeterminate")
        self.assertEqual(classify(720,[Passage(800,700)],300,True,True),"indeterminate")
