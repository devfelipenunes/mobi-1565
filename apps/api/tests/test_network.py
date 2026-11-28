import io,zipfile,unittest
from mobility.network import gtfs_lines,route_shapes,bike_points,transfer_candidates,NetworkPoint
from mobility.adapters.gtfs import Schedule
from mobility.domain import GeoPoint,Mode,SourceRef

class Tests(unittest.TestCase):
    def test_schedule_lines_shapes(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:
            for n,c in {"stops.txt":"stop_id,stop_name,stop_lat,stop_lon\ns,A,-22.9,-43.2\n","routes.txt":"route_id,route_short_name,route_long_name,route_type\n001,A,Line A,3\n","trips.txt":"route_id,shape_id\n001,x\n","stop_times.txt":"trip_id\nt\n","shapes.txt":"shape_id,shape_pt_sequence,shape_pt_lat,shape_pt_lon\nx,2,-22.91,-43.2\nx,1,-22.9,-43.2\n"}.items():z.writestr(n,c)
        s=Schedule(b.getvalue(),"test")
        self.assertEqual(next(gtfs_lines(s)).ref.identifier,"001")
        self.assertEqual(route_shapes(s,"001")["x"][0].latitude,-22.9)
        with self.assertRaises(ValueError):route_shapes(s,"001",1)
    def test_bike_transfer(self):
        class Reader:
            def read(self,url):return {"data":{"stations":[{"station_id":"001","name":"Bike","lat":-22.9,"lon":-43.2}]}}
        p,=bike_points(Reader())
        origin=NetworkPoint(SourceRef("metro","1"),Mode.METRO,"Station",p.point)
        self.assertEqual(transfer_candidates(origin,[p,origin]),((p,0),))
        self.assertEqual(p.ref.namespace,"gbfs:bike_rio")
