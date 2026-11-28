import unittest
from mobility.interval_candidates import detect,investigate
class CandidateTests(unittest.TestCase):
    def rows(self):
        return [dict(servico="006",shape_id="A",stop_id="0001",stop_sequence="2",chegada_observada=f"2026-11-21T13:{m}:00Z",id_veiculo=v) for m,v in [("00","a"),("01","b"),("03","c"),("35","d")]]
    def test_detection(self):
        events=detect(self.rows())
        self.assertEqual({x["kind"] for x in events},{"long_interval","short_interval"})
        self.assertEqual({x["interval_seconds"] for x in events},{60,1920})
        self.assertEqual(events[0]["line"],"006")
        self.assertEqual(detect(reversed(self.rows())),events)
        self.assertTrue(all(x["historical"] for x in events))
        self.assertFalse(investigate(events[0])["public_notice_allowed"])
        self.assertTrue(investigate(events[0])["requires_human"])
    def test_coverage_and_limits(self):
        self.assertEqual(detect(self.rows()[:3]),[])
        self.assertEqual(detect(self.rows()+self.rows()),detect(self.rows()))
        self.assertEqual(len(detect(self.rows(),1)),1)
        with self.assertRaises(ValueError):detect(self.rows(),0)
