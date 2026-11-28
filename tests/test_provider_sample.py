import unittest
from research.provider_sample import profile
class T(unittest.TestCase):
    def test_zero_is_present(self):
        self.assertEqual(profile([{"velocidade":0}])["present"]["velocidade"],1)
    def test_empty(self):
        self.assertEqual(profile([])["rows"],0)
