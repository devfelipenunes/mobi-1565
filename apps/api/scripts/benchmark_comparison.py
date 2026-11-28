import json
from benchmark_core import measure
from mobility.analytics import nearest
from mobility.domain import GeoPoint,SourceRef
from mobility.geospatial import distance_m
def main():
    out=[]
    for n in (1000,10000,50000):
        origin=GeoPoint(-22.9,-43.2)
        points=[(SourceRef("fixture",str(i)),GeoPoint(-22.9+(i%100)/10000,-43.2+(i%200)/10000)) for i in range(n)]
        def baseline():return tuple(sorted(((r,distance_m(origin,p)) for r,p in points),key=lambda x:(x[1],x[0].namespace,x[0].identifier))[:10])
        assert baseline()==nearest(origin,points,10)
        out.append({"n":n,"sort":measure(baseline),"heap":measure(lambda:nearest(origin,points,10))})
    print(json.dumps(out,indent=2))
if __name__=="__main__":main()
