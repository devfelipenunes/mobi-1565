import unittest
from research.evidence_policy import classify,episode_review
class Tests(unittest.TestCase):
    def test_support(self):
        r=dict(interval_s=1800,nominal_s=300,prior_intervals=3,prior_median_s=500,dual_reference=True)
        self.assertEqual(classify(r),"dual_supported")
        self.assertEqual(classify(r,5),"nominal_only_insufficient_history")
        self.assertEqual(classify({**r,"dual_reference":False}),"indeterminate")
        self.assertEqual(classify({**r,"prior_intervals":0,"prior_median_s":None,"dual_reference":False}),"nominal_only_no_history")
        self.assertEqual(classify({**r,"nominal_s":0}),"indeterminate")
        self.assertEqual(classify({**r,"interval_s":600}),"outside_nominal_candidate")
        self.assertEqual(classify({**r,"prior_median_s":1000,"dual_reference":False}),"nominal_only_history_disagrees")
    def test_persistence(self):
        ctx=dict(date="2026-11-21",line="006",direction_id="0",shape_id="s")
        r=dict(**ctx,interval_s=1800,nominal_s=300,prior_intervals=5,prior_median_s=500,dual_reference=True)
        rows=[dict(**r,id=str(i),stop_sequence=str(i)) for i in range(3)]
        e=dict(**ctx,observations=3)
        self.assertEqual(episode_review(e,rows),"dual_multistop_review")
        self.assertEqual(episode_review(e,rows,minimum_stops=5),"dual_limited_review")
        self.assertEqual(episode_review(e,rows[:2]),"indeterminate")
        self.assertEqual(episode_review(e,rows+[rows[0]]),"indeterminate")
