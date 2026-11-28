import io,os,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
try:
    from fastapi.testclient import TestClient
    from main import app
except (ImportError,RuntimeError):
    TestClient=None

def fixture():
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as z:
        for n,c in {"stops.txt":"stop_id,stop_name,stop_lat,stop_lon\n001,A,-22.9,-43.2\n002,B,-22.8,-43.1\n","routes.txt":"route_id,route_short_name,route_long_name,route_type\nR,A,Line,3\n","trips.txt":"route_id,shape_id\nR,S\n","stop_times.txt":"trip_id\nT\n","shapes.txt":"shape_id,shape_pt_sequence,shape_pt_lat,shape_pt_lon\nS,1,-22.9,-43.2\nS,2,-22.8,-43.1\n"}.items(): z.writestr(n,c)
    return b.getvalue()

@unittest.skipIf(TestClient is None,"HTTP dependencies missing")
class Tests(unittest.TestCase):
    def test_network_queries(self):
        with tempfile.TemporaryDirectory() as tmp,TestClient(app) as c:
            path=Path(tmp)/"sample.zip";path.write_bytes(fixture())
            with patch.dict(os.environ,{"MOBILITY_GTFS_PATH":str(path)}):
                r=c.get("/v1/network/stops?limit=1").json()
                self.assertEqual(r["items"][0]["id"],"001")
                self.assertTrue(r["has_more"])
                self.assertEqual(c.get("/v1/network/lines").json()["items"][0]["id"],"R")
                self.assertEqual(len(c.get("/v1/network/shapes?route_id=R").json()["features"]),1)
            with patch.dict(os.environ,{"MOBILITY_GTFS_PATH":""}):
                self.assertEqual(c.get("/v1/network/stops").status_code,503)
