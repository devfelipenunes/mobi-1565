import unittest
from research.territory_access import assess,xy
class T(unittest.TestCase):
    def test_centroid(self):
        self.assertEqual(assess([{"attributes":{"fid":1,"total_de_p":10,"bairro":"a"},"centroid":{"x":-43,"y":-22}}],[xy(-22,-43)])["within_500m_centroid_population"],10)
