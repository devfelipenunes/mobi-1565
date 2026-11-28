import unittest
from research.headway_history import gaps
class T(unittest.TestCase):
    def test_intervals(self):
        rows=[dict(servico="1",shape_id="a",stop_id="s",stop_sequence="1",id_veiculo=str(i),chegada_observada="2026-11-21T13:%02d:00Z"%(i*5)) for i in range(4)]
        self.assertEqual(gaps(rows)["median_min"],5)
