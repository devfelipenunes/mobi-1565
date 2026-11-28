"""GTFS RT pilot: exact-trip association only, separate database and provenance."""
import hashlib,hmac,json
from collections import Counter
from datetime import datetime,timezone,timedelta
from urllib.request import Request,build_opener
from .adapters.http import NoRedirect
from .adapters.gtfs import Schedule
from .domain import GeoPoint,utc
from .operational_ingest import stamp,minute_of,persist,bind_source
from .recent_positions import materialize_frame

RT_URL="https://dados.mobilidade.rio/gtfs/realtime/onibus/vehicle-positions"
SCHEDULE_URL="https://dados.mobilidade.rio/gtfs/schedule"

def download(url,cap):
    if url not in (RT_URL,SCHEDULE_URL):raise ValueError("untrusted source")
    with build_opener(NoRedirect()).open(Request(url,headers={"User-Agent":"mobi-1565/0.1"}),timeout=15) as r:
        body=r.read(cap+1)
    if len(body)>cap:raise ValueError("source size limit")
    return body

def trip_index(body):
    schedule=Schedule(body,"gtfs:bus",max_uncompressed=768*1024*1024)
    routes={r["route_id"]:r.get("route_short_name") or "" for r in schedule.rows("routes.txt")}
    trips={};ambiguous=set()
    for t in schedule.rows("trips.txt"):
        tid=t["trip_id"];route=t.get("route_id");direction=t.get("direction_id");shape=t.get("shape_id")
        line=t.get("trip_short_name") or routes.get(route,"")
        if not tid or not route or route not in routes or direction not in ("0","1") or not shape or not line:continue
        value=(route,int(direction),shape,line)
        if tid in trips and trips[tid]!=value:ambiguous.add(tid)
        trips[tid]=value
    for tid in ambiguous:trips.pop(tid,None)
    return trips,hashlib.sha256(body).hexdigest()

def normalize(body,trips,key,now):
    from google.transit import gtfs_realtime_pb2 as pb
    from google.protobuf.message import DecodeError
    if len(key)<32 or len(body)>16*1024*1024:raise ValueError("input limits")
    now=utc(now);feed=pb.FeedMessage()
    try:feed.ParseFromString(body)
    except DecodeError as exc:raise ValueError("invalid protobuf") from exc
    if not feed.IsInitialized() or not feed.header.gtfs_realtime_version or feed.header.incrementality==pb.FeedHeader.DIFFERENTIAL:
        raise ValueError("invalid full feed")
    rows={};counts=Counter()
    for entity in feed.entity:
        if not entity.HasField("vehicle"):continue
        counts["received"]+=1
        v=entity.vehicle
        try:
            if entity.is_deleted or not v.HasField("position") or not v.HasField("vehicle") or not v.vehicle.id or not v.HasField("timestamp"):raise ValueError("missing")
            point=GeoPoint(v.position.latitude,v.position.longitude)
            observed=datetime.fromtimestamp(v.timestamp,timezone.utc)
            if not timedelta(0)<=now-observed<=timedelta(minutes=10):raise ValueError("age")
            token=hmac.new(key,("gtfs:bus:"+v.vehicle.id).encode(),hashlib.sha256).hexdigest()
            context=None
            if v.HasField("trip") and v.trip.trip_id:
                candidate=trips.get(v.trip.trip_id)
                if candidate and v.trip.route_id==candidate[0] and (not v.trip.HasField("direction_id") or v.trip.direction_id==candidate[1]):
                    context=candidate
            counts["matched_trip" if context else "unmatched_trip"]+=1
            route,direction,shape,line=context or (v.trip.route_id if v.HasField("trip") and v.trip.route_id else None,None,None,None)
            row={"vehicle_token":token,"provider":"gtfs:bus","observed_at":stamp(observed),"provider_received_at":None,
                 "latitude":point.latitude,"longitude":point.longitude,"line":line,"route_id":route,"shape_id":shape,"direction_id":direction}
            payload=json.dumps(row,sort_keys=True,separators=(",",":"),allow_nan=False)
            fp=hashlib.sha256(payload.encode()).hexdigest()
            rows[fp]=(stamp(observed),payload)
        except (ValueError,OverflowError,OSError):counts["rejected"]+=1
    return rows,dict(counts)

def collect(db,body,trips,key,now):
    bind_source(db,"gtfs.bus")
    rows,counts=normalize(body,trips,key,now)
    persist(db,{"mode":"bus","minute":stamp(minute_of(now)),"collected":stamp(now),"state":"observed","pages":1,
       "received":counts.get("received",0),"rejected":counts.get("rejected",0),"providers":{"gtfs.bus":"observed"},"rows":rows,"latest_gtfs_frame":materialize_frame(rows,now)})
    return {"source":"gtfs.bus","coverage_verified":False,"identity_crosswalk_verified":False,"unique_records":len(rows),**counts}
