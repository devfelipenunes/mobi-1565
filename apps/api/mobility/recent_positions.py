"""Latest complete GTFS receipt only. No cross-feed identity or fleet inference."""
import hashlib,json,math
from datetime import timedelta
from .adapters.feeds import parse_time
from .domain import utc
from .operational_ingest import stamp,source_name
MAX_POINTS=3000
MAX_BYTES=512*1024
MAX_AGE=180

def materialize_frame(rows,now):
    # Use this receipt, not first_collected (deduplicated across receipts).
    seen={};conflicts=set()
    for observed,payload in rows.values():
        p=json.loads(payload);token=p["vehicle_token"];t=parse_time(observed)
        old=seen.get(token)
        if old is None or t>old[0]:seen[token]=(t,p);conflicts.discard(token)
        elif t==old[0] and p!=old[1]:conflicts.add(token)
    if len(seen)>MAX_POINTS:raise ValueError("frame too large")
    order=sorted(seen,key=lambda token:hashlib.sha256((stamp(now)+token).encode()).digest())
    points=[]
    for token in order:
        if token in conflicts:continue
        t,p=seen[token]
        line=p["line"] if isinstance(p["line"],str) and 0<len(p["line"])<=32 and p["direction_id"] in (0,1) else None
        points.append({"longitude":p["longitude"],"latitude":p["latitude"],"observed_at":stamp(t),"line":line,"direction":str(p["direction_id"]) if line else None})
    raw=json.dumps(points,separators=(",",":"),allow_nan=False)
    if len(raw.encode())>MAX_BYTES:raise ValueError("frame payload too large")
    return raw

def project(db,now,line="",direction=""):
    now=utc(now)
    if source_name(db)!="gtfs.bus":raise ValueError("GTFS pilot required")
    # One consistent read transaction; no stale older success after a later failure.
    db.execute("BEGIN")
    try:
        attempt=db.execute("SELECT collected,state FROM attempts WHERE mode='bus' ORDER BY collected DESC LIMIT 1").fetchone()
        frame=db.execute("SELECT collected,payload FROM gtfs_latest_frame WHERE id=1").fetchone()
    finally:db.rollback()
    out={"kind":"gtfs_recent_positions","source":"gtfs.bus","coverage_verified":False,"identity_crosswalk_verified":False,"line":line,"direction":direction,
         "checked_at":stamp(now),"received_at":frame[0] if frame else None,"max_age_seconds":MAX_AGE,"state":"unavailable","total":None,"recent_total":None,"matched_total":None,"points":[]}
    if not attempt or not frame or attempt[1]!="observed" or attempt[0]!=frame[0]:return out
    received=parse_time(frame[0]);age=(now-received).total_seconds()
    if age<0:raise ValueError("future receipt")
    if age>MAX_AGE:out["state"]="stale";return out
    if len(frame[1].encode())>MAX_BYTES:raise ValueError("frame bound")
    raw=json.loads(frame[1])
    if not isinstance(raw,list) or len(raw)>MAX_POINTS:raise ValueError("frame count")
    recent=[]
    for p in raw:
        if not isinstance(p,dict) or set(p)!={"longitude","latitude","observed_at","line","direction"}:raise ValueError("point schema")
        if any(type(p[k]) not in (int,float) or not math.isfinite(p[k]) or abs(p[k])>bound for k,bound in (("longitude",180),("latitude",90))):raise ValueError("coordinates")
        t=parse_time(p["observed_at"])
        if t>received:raise ValueError("future observation")
        if p["line"] is None:
            if p["direction"] is not None:raise ValueError("unmatched direction")
        elif not isinstance(p["line"],str) or not 0<len(p["line"])<=32 or p["direction"] not in ("0","1"):raise ValueError("matched context")
        if (now-t).total_seconds()<=MAX_AGE:recent.append(p)
    if not recent:out["state"]="no_recent_observations";return out
    selected=[p for p in recent if (not line or p["line"]==line) and (not direction or p["direction"]==direction)]
    out.update(state="recent" if selected else "no_match",total=len(selected),recent_total=len(recent),matched_total=sum(p["line"] is not None for p in recent),
               points=[{"id":"recent-"+str(i),**p} for i,p in enumerate(selected)])
    if len(json.dumps(out,separators=(",",":"),allow_nan=False).encode())>MAX_BYTES:raise ValueError("response bound")
    return out
