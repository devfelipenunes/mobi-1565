"""Shadow-only route/direction/geometry association. Never feeds operational metrics."""
from collections import Counter,defaultdict
from datetime import datetime,timezone,timedelta
from .adapters.gtfs import Schedule
from .domain import GeoPoint,utc
from .operational_projection import Shape,xy

def index(body):
    schedule=Schedule(body,"gtfs:audit",max_uncompressed=768*1024*1024)
    routes={r["route_id"]:r.get("route_short_name") or "" for r in schedule.rows("routes.txt")}
    trips={};ambiguous=set();contexts=defaultdict(set);unsafe=set()
    for t in schedule.rows("trips.txt"):
        tid=t["trip_id"];route=t.get("route_id");direction=t.get("direction_id");shape=t.get("shape_id")
        line=t.get("trip_short_name") or routes.get(route,"")
        if route not in routes:continue
        if direction not in ("0","1"):
            unsafe.update((route,d) for d in (0,1));continue
        key=(route,int(direction))
        if not shape or not line:
            unsafe.add(key);continue
        value=(route,int(direction),shape,line)
        contexts[key].add(value)
        if tid in trips and trips[tid]!=value:ambiguous.add(tid)
        if tid:trips[tid]=value
    for tid in ambiguous:trips.pop(tid,None)
    wanted={v[2] for values in contexts.values() for v in values}
    points=defaultdict(list);invalid=set()
    for r in schedule.rows("shapes.txt"):
        sid=r["shape_id"]
        if sid not in wanted:continue
        try:
            p=GeoPoint(float(r["shape_pt_lat"]),float(r["shape_pt_lon"]))
            if not (-24<=p.latitude<=-21 and -45<=p.longitude<=-41):raise ValueError("outside region")
            points[sid].append((int(r["shape_pt_sequence"]),xy(p.latitude,p.longitude)))
        except (ValueError,TypeError,KeyError):invalid.add(sid)
    shapes={}
    for sid,pts in points.items():
        if sid in invalid or len(pts)<2 or len({i for i,_ in pts})!=len(pts):continue
        ordered=[p for _,p in sorted(pts)]
        if any(abs(a[0]-b[0])+abs(a[1]-b[1])>20000 for a,b in zip(ordered,ordered[1:])):continue
        shapes[sid]=Shape(ordered)
    return trips,contexts,unsafe,shapes

def infer(route,direction,point,contexts,unsafe,shapes):
    key=(route,direction)
    candidates=contexts.get(key,set())
    if key in unsafe:return None,"incomplete_context"
    if not candidates:return None,"no_route_direction"
    if len(candidates)>50:return None,"capacity"
    if any(v[2] not in shapes for v in candidates):return None,"missing_geometry"
    # Do not accept a nearest shape if another candidate is also within 80 m.
    # A single plausible candidate must be within 30 m.
    near=[]
    for v in candidates:
        p=shapes[v[2]].project(*point,radius=80)
        if p is not None:near.append((v,p[0]))
    if len(near)!=1:return None,"ambiguous_geometry" if near else "off_geometry"
    v,dist=near[0]
    if dist>30:return None,"distance_margin"
    return v,"shadow_match"

def audit(body,schedule,now):
    from google.transit import gtfs_realtime_pb2 as pb
    now=utc(now)
    trips,contexts,unsafe,shapes=index(schedule)
    feed=pb.FeedMessage();feed.ParseFromString(body)
    if not feed.IsInitialized() or feed.header.incrementality==pb.FeedHeader.DIFFERENTIAL:raise ValueError("invalid full feed")
    counts=Counter();unmatched=Counter();shadow=Counter();control=Counter()
    for entity in feed.entity:
        if not entity.HasField("vehicle"):continue
        counts["received"]+=1
        v=entity.vehicle
        try:
            if entity.is_deleted or not v.HasField("position") or not v.HasField("vehicle") or not v.vehicle.id or not v.HasField("timestamp"):raise ValueError()
            p=GeoPoint(v.position.latitude,v.position.longitude)
            observed=datetime.fromtimestamp(v.timestamp,timezone.utc)
            if not timedelta(0)<=now-observed<=timedelta(minutes=10):raise ValueError()
        except (ValueError,OverflowError,OSError):
            counts["rejected"]+=1;continue
        t=v.trip
        exact=trips.get(t.trip_id)
        if not t.trip_id:reason="missing_trip_id"
        elif exact is None:reason="unknown_or_ineligible_trip"
        elif t.route_id!=exact[0]:reason="route_conflict"
        elif t.HasField("direction_id") and t.direction_id!=exact[1]:reason="direction_conflict"
        else:reason="exact"
        counts[reason]+=1
        if reason!="exact":unmatched[reason]+=1
        if reason in ("route_conflict","direction_conflict"):
            shadow["explicit_conflict_abstain"]+=1;continue
        if not t.route_id or not t.HasField("direction_id") or t.direction_id not in (0,1):
            (control if reason=="exact" else shadow)["missing_route_direction"]+=1;continue
        guess,status=infer(t.route_id,t.direction_id,xy(p.latitude,p.longitude),contexts,unsafe,shapes)
        if reason=="exact":
            control["agree" if guess==exact else "disagree" if guess else status]+=1
        else:shadow[status]+=1
    return {"counts":dict(counts),"unmatched_reasons":dict(unmatched),"shadow_results":dict(shadow),
        "exact_trip_holdout":dict(control),"indexed_shapes":len(shapes),"indexed_trips":len(trips),
        "coverage_verified":False,"production_fallback_enabled":False,
        "limitations":"Single GPS position; agreement with planned trip is a proxy, not verified actual trajectory. No inference used by the collector."}
