import unittest
from research.telemetry_quality import profile
class TestTelemetry(unittest.TestCase):
    def test_missing_and_duplicate(self):
        a={"modo":"onibus","fornecedor":"x","id_veiculo":"1","datetime":"2026-11-28T12:00:00Z","datetime_servidor":"2026-11-28T12:00:05Z","latitude":-22,"longitude":-43,"velocidade":0}
        p=profile([a,a])[0]
        self.assertEqual(p["present"]["velocidade"],2)
        self.assertEqual(p["present"]["hdop"],0)
        self.assertEqual(p["repeated_vehicle_timestamp"],1)
        self.assertEqual(p["lag_median_seconds"],5)
    def test_negative_lag(self):
        p=profile([{"datetime":"2026-11-28T12:00:05Z","datetime_servidor":"2026-11-28T12:00:00Z"}])[0]
        self.assertEqual(p["negative_lag"],1)
        self.assertIsNone(p["lag_median_seconds"])
