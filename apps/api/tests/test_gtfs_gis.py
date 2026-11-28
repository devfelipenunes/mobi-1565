import unittest
import io
import zipfile
from datetime import datetime, timezone
from google.transit import gtfs_realtime_pb2
from mobility.adapters.gtfs import Schedule, service_seconds, vehicle_positions
from mobility.adapters.arcgis import metro_stations
from mobility.domain import Mode

def archive():
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("stops.txt", "stop_id,stop_name,stop_lat,stop_lon\n001,Test,-22.9,-43.2\n")
        for name in ("routes.txt", "trips.txt", "stop_times.txt"):
            z.writestr(name, "id\n")
    return b.getvalue()

class Tests(unittest.TestCase):
    def test_schedule(self):
        stop, = Schedule(archive(), "gtfs:test").stops()
        self.assertEqual(stop.ref.identifier, "001")
        self.assertEqual(stop.point.longitude, -43.2)
        self.assertEqual(service_seconds("25:30:00"), 91800)
        with self.assertRaises(ValueError): service_seconds("25:60:00")
        with self.assertRaises(ValueError): Schedule(archive(), "gtfs:test", 1)
    def test_realtime(self):
        feed = gtfs_realtime_pb2.FeedMessage()
        feed.header.gtfs_realtime_version = "2.0"
        v = feed.entity.add(); v.id = "1"
        v.vehicle.vehicle.id = "001"
        v.vehicle.position.latitude = -22.9
        v.vehicle.position.longitude = -43.2
        x = feed.entity.add(); x.id = "2"; x.vehicle.vehicle.id = "002"
        records, skipped = vehicle_positions(feed.SerializeToString(), Mode.BUS, "gtfs:bus", datetime.now(timezone.utc))
        self.assertEqual(skipped, 1)
        self.assertEqual(records[0].vehicle.identifier, "001")
        self.assertIsNone(records[0].provenance.observed_at)
    def test_gis(self):
        class Reader:
            def read(self, url):
                self.url = url
                return {"spatialReference":{"wkid":4326}, "geometryType":"esriGeometryPoint","features":[{"attributes":{"OBJECTID":7},"geometry":{"x":-43.2,"y":-22.9}}],"exceededTransferLimit":True}
        r = Reader()
        rows, more = metro_stations(r, 10, 5)
        self.assertEqual(rows[0].ref.identifier, "7")
        self.assertTrue(more)
        self.assertIn("outSR=4326", r.url)
