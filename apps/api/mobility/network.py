"""Static network records and explicit source-scoped joins."""
from dataclasses import dataclass
from .domain import GeoPoint, SourceRef, Mode
from .adapters.gtfs import Schedule
from .adapters.feeds import JsonReader, rows_of, source_id
from .geospatial import distance_m

@dataclass(frozen=True, slots=True)
class NetworkPoint:
    ref: SourceRef
    mode: Mode
    name: str
    point: GeoPoint

@dataclass(frozen=True, slots=True)
class Line:
    ref: SourceRef
    short_name: str
    long_name: str
    route_type: str

def gtfs_lines(schedule: Schedule):
    for row in schedule.rows("routes.txt"):
        yield Line(SourceRef(schedule.namespace,row["route_id"]),row.get("route_short_name",""),row.get("route_long_name",""),row["route_type"])

def gtfs_points(schedule: Schedule, mode: Mode):
    for stop in schedule.stops():
        if stop.point is not None:
            yield NetworkPoint(stop.ref,mode,stop.name,stop.point)

def route_shapes(schedule: Schedule, route_id: str, max_points: int=10000):
    if not 1 <= max_points <= 100000:
        raise ValueError("invalid point limit")
    shapes={r["shape_id"] for r in schedule.rows("trips.txt") if r["route_id"]==route_id and r.get("shape_id")}
    result={}
    count=0
    for row in schedule.rows("shapes.txt"):
        sid=row["shape_id"]
        if sid not in shapes: continue
        count+=1
        if count>max_points: raise ValueError("shape point limit exceeded")
        point=GeoPoint(float(row["shape_pt_lat"]),float(row["shape_pt_lon"]))
        result.setdefault(sid,[]).append((int(row["shape_pt_sequence"]),point))
    return {sid:tuple(p for _,p in sorted(rows,key=lambda x:x[0])) for sid,rows in sorted(result.items())}

BIKE_INFO="https://riodejaneiro.publicbikesystem.net/customer/gbfs/v3.0/station_information"
def bike_points(reader:JsonReader):
    data=reader.read(BIKE_INFO)
    return tuple(NetworkPoint(SourceRef("gbfs:bike_rio",source_id(row["station_id"])),Mode.BICYCLE,str(row.get("name","")),GeoPoint(float(row["lat"]),float(row["lon"]))) for row in rows_of(data["data"]["stations"]))

def transfer_candidates(origin:NetworkPoint, candidates, radius_m:float=500, limit:int=10):
    from math import isfinite
    if not isfinite(radius_m) or not 0<=radius_m<=10000 or not 1<=limit<=100:
        raise ValueError("invalid query limits")
    pairs=[]
    for p in candidates:
        if p.mode==origin.mode: continue
        d=distance_m(origin.point,p.point)
        if d<=radius_m: pairs.append((p,d))
    return tuple(sorted(pairs,key=lambda x:(x[1],x[0].ref.namespace,x[0].ref.identifier))[:limit])
