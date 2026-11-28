import io
import json
import unittest
import zipfile
from unittest.mock import patch
from urllib.error import HTTPError
from research.probe import summarize, probe

class ProbeTests(unittest.TestCase):
    def payload(self, kind, obj):
        return summarize(kind, json.dumps(obj).encode())

    def test_its_non_null_and_pagination(self):
        result = self.payload("its", {"data": [{"id_veiculo": "X", "latitude": 1, "longitude": 2, "datetime": "t", "shape_id": None}], "providers_status": {"a": "ok"}, "minuto_utc": "t", "next_cursor": "next"})
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["non_null"]["shape_id"], 0)
        self.assertTrue(result["has_next_page"])

    def test_empty_its(self):
        self.assertEqual(self.payload("its", {"data": [], "providers_status": {}, "minuto_utc": "t"})["state"], "empty")

    def test_invalid_vehicle(self):
        with self.assertRaises(ValueError):
            self.payload("its", {"data": [{}], "providers_status": {}, "minuto_utc": "t"})

    def test_gbfs(self):
        self.assertEqual(self.payload("stations", {"data": {"stations": [{"station_id": "1"}, {"station_id": "1"}]}})["unique_stations"], 1)

    def test_arcgis_error_not_success(self):
        with self.assertRaises(ValueError):
            self.payload("count", {"error": {"code": 400}})

    def test_ckan(self):
        self.assertEqual(self.payload("ckan", {"success": True, "result": {"count": 53}})["catalog_count"], 53)

    def test_route(self):
        self.assertEqual(self.payload("osrm", {"code": "Ok", "routes": [{"distance": 100, "duration": 10}]})["distance_m"], 100)

    def test_zip(self):
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as z:
            for name in ("stops.txt", "trips.txt", "routes.txt", "stop_times.txt"):
                z.writestr(name, "header\n")
        self.assertEqual(summarize("zip", b.getvalue())["state"], "data")

    def test_protobuf(self):
        from google.transit import gtfs_realtime_pb2
        f = gtfs_realtime_pb2.FeedMessage()
        f.header.gtfs_realtime_version = "2.0"
        e = f.entity.add()
        e.id = "test"
        e.vehicle.vehicle.id = "test"
        self.assertEqual(summarize("protobuf", f.SerializeToString())["vehicles"], 1)

    def test_http_error(self):
        with patch("urllib.request.urlopen", side_effect=HTTPError("https://example.com", 401, "Unauthorized", {}, None)):
            result = probe({"id": "test", "url": "https://example.com", "kind": "health"}, 1)
        self.assertEqual(result["http_status"], 401)
        self.assertEqual(result["state"], "http_error")

if __name__ == "__main__":
    unittest.main()
