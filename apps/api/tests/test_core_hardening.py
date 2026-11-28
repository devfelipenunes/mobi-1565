import unittest
from datetime import datetime,timezone,timedelta
from mobility.analytics import nearest
from mobility.geospatial import distance_m
from mobility.domain import GeoPoint,SourceRef,Mode,Provenance,VehiclePosition
from mobility.network import NetworkPoint
from mobility.network_tools import transfer_tool,quality_tool

class Tests(unittest.TestCase):
    def test_heap_reference_and_ties(self):
        origin=GeoPoint(0,0)
        rows=[(SourceRef("n",str(i)),GeoPoint(0,i%7/1000)) for i in range(200)]
        expected=tuple(sorted(((r,distance_m(origin,p)) for r,p in rows),key=lambda x:(x[1],x[0].namespace,x[0].identifier))[:10])
        self.assertEqual(nearest(origin,iter(rows),10),expected)
    def test_tools(self):
        p=GeoPoint(0,0)
        a=NetworkPoint(SourceRef("m","1"),Mode.METRO,"A",p)
        b=NetworkPoint(SourceRef("b","1"),Mode.BICYCLE,"B",p)
        self.assertEqual(transfer_tool(a,[a,b])["matches"][0]["mode"],"bicycle")
        t=datetime.now(timezone.utc)
        v=VehiclePosition(SourceRef("x","1"),Mode.BUS,p,Provenance("its",t,t))
        late=VehiclePosition(SourceRef("x","2"),Mode.BUS,p,Provenance("its",t,t+timedelta(seconds=1)))
        self.assertEqual(quality_tool([v,late],t,60)["quality"]["total"],1)
