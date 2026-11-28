import json, urllib.request, time
def get(url, cap=32*1024*1024):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"mobi-1565-research/0.3"}),timeout=25) as r:
        b=r.read(cap+1)
    if len(b)>cap: raise ValueError("size limit")
    return b
def emit(p): print(json.dumps(p,ensure_ascii=False,indent=2))

import csv,io,zipfile,math
from collections import defaultdict,Counter
from google.transit import gtfs_realtime_pb2
def distance(p,a,b):
    # local equirectangular point-to-segment approximation, metres
    k=111195; c=math.cos(math.radians(p[0]))
    ax,ay=(a[1]-p[1])*k*c,(a[0]-p[0])*k
    bx,by=(b[1]-p[1])*k*c,(b[0]-p[0])*k
    dx,dy=bx-ax,by-ay;d=dx*dx+dy*dy
    t=max(0,min(1,-(ax*dx+ay*dy)/d)) if d else 0
    return math.hypot(ax+t*dx,ay+t*dy)
def score(point,shape):
    return min((distance(point,a,b) for a,b in zip(shape,shape[1:])),default=float("inf"))
def main():
    z=zipfile.ZipFile(io.BytesIO(get("https://dados.mobilidade.rio/gtfs/schedule")))
    def read(n):return csv.DictReader(io.TextIOWrapper(z.open(n),encoding="utf-8-sig"))
    routes=defaultdict(set);trip_shape={}
    for r in read("trips.txt"):
        if r.get("shape_id"):
            routes[(r["route_id"],r.get("direction_id",""))].add(r["shape_id"]);trip_shape[r["trip_id"]]=r["shape_id"]
    pts=defaultdict(list)
    for r in read("shapes.txt"):pts[r["shape_id"]].append((int(r["shape_pt_sequence"]),float(r["shape_pt_lat"]),float(r["shape_pt_lon"])))
    shapes={k:[(a,b) for _,a,b in sorted(v)] for k,v in pts.items()}
    f=gtfs_realtime_pb2.FeedMessage();f.ParseFromString(get("https://dados.mobilidade.rio/gtfs/realtime/onibus/vehicle-positions"))
    stats=Counter()
    for e in f.entity[:300]:
        if not e.HasField("vehicle"):continue
        v=e.vehicle;t=v.trip;stats["sampled"]+=1
        if not v.HasField("position"):continue
        if t.trip_id in trip_shape:stats["exact_trip"]+=1;continue
        direction=str(t.direction_id) if t.HasField("direction_id") else None
        cand=routes.get((t.route_id,direction),set()) if direction is not None else set().union(*(routes.get((t.route_id,d),set()) for d in ("0","1","")))
        p=(v.position.latitude,v.position.longitude)
        ds=sorted(score(p,shapes[s]) for s in cand if s in shapes)
        if not ds:stats["no_candidate"]+=1
        elif ds[0]>60:stats["outside_60m"]+=1
        elif len(ds)>1 and ds[1]-ds[0]<20:stats["ambiguous"]+=1
        else:stats["geometry_candidate"]+=1
    emit({"counts":dict(stats),"caveat":"Heuristic candidate only, no ground truth; threshold 60m and margin 20m, no trip identity inferred."})
if __name__=="__main__":main()
