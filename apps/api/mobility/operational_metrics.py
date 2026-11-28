"""Bounded receipt-window pilot. No nominal comparison, fleet inference or public alerts."""
import hashlib,json
from collections import defaultdict,Counter
from datetime import timedelta,datetime,timezone
from statistics import median
from .adapters.gtfs import Schedule
from .operational_projection import Shape,Engine,xy
from .operational_ingest import stamp,minute_of
from .adapters.feeds import parse_time
from .domain import utc,GeoPoint

MAX_ROWS=200000
SCHEMA="""CREATE TABLE IF NOT EXISTS operational_materialized (
 mode TEXT PRIMARY KEY, cutoff TEXT NOT NULL, digest TEXT NOT NULL, payload TEXT NOT NULL
)"""

def geometry(body):
    """Use only shapes with one unambiguous route/direction and stop sequence."""
    schedule=Schedule(body,"gtfs:rio",max_uncompressed=768*1024*1024)
    digest=hashlib.sha256(body).hexdigest()
    trip_context={}
    contexts=defaultdict(set)
    for t in schedule.rows("trips.txt"):
        sid=t.get("shape_id")
        if not sid:continue
        direction=t.get("direction_id")
        route=t.get("route_id")
        if not route or direction not in ("0","1"):continue
        trip_context[t["trip_id"]]=(sid,route,int(direction))
        contexts[sid].add((route,int(direction),t.get("trip_short_name") or ""))
    sequences=defaultdict(list)
    for r in schedule.rows("stop_times.txt"):
        if r["trip_id"] in trip_context:
            sequences[r["trip_id"]].append((int(r["stop_sequence"]),r["stop_id"]))
    signatures=defaultdict(set)
    for trip,(sid,route,direction) in trip_context.items():
        seq=tuple(sorted(sequences.get(trip,())))
        if seq:signatures[sid].add(seq)
    allowed={s for s,v in contexts.items() if len(v)==1 and len(signatures[s])==1}
    points=defaultdict(list)
    for r in schedule.rows("shapes.txt"):
        sid=r["shape_id"]
        if sid in allowed:
            p=GeoPoint(float(r["shape_pt_lat"]),float(r["shape_pt_lon"]))
            points[sid].append((int(r["shape_pt_sequence"]),xy(p.latitude,p.longitude)))
    stops={s.ref.identifier:xy(s.point.latitude,s.point.longitude) for s in schedule.stops() if s.point}
    result={};metadata={}
    for sid,pts in points.items():
        if len(pts)<2:continue
        sh=Shape([p for _,p in sorted(pts)])
        prev=None
        seq=next(iter(signatures[sid]))
        if len({s for _,s in seq})!=len(seq):continue
        for _,stop in seq:
            if stop not in stops:break
            p=sh.project(*stops[stop],prev,window=(-50,6000))
            if p is None or (prev is not None and p[1]<=prev):break
            sh.stops.append((p[1],stop));prev=p[1]
        if len(sh.stops)!=len(seq) or len(sh.stops)<2:continue
        result[sid]=sh
        route,direction,line=next(iter(contexts[sid]))
        metadata[sid]=(route,direction,{stop:i for i,stop in seq},line)
    return result,metadata,digest

def replay(db,mode,start,end,shapes,metadata,gtfs_hash):
    start,end=utc(start),utc(end)
    if mode not in ("bus","brt","tram") or start!=minute_of(start) or end!=minute_of(end) or not start<end or end-start>timedelta(hours=1):
        raise ValueError("invalid replay window")
    rows=db.execute("""SELECT first_collected,payload FROM observations
      WHERE mode=? AND first_collected>=? AND first_collected<? AND observed<first_collected
      ORDER BY first_collected,fingerprint LIMIT ?""",(mode,stamp(start),stamp(end),MAX_ROWS+1)).fetchall()
    if len(rows)>MAX_ROWS:raise OverflowError("receipt window capacity")
    buckets=defaultdict(list);quality=Counter()
    for receipt,raw in rows:
        r=json.loads(raw)
        sid=r.get("shape_id")
        meta=metadata.get(sid)
        if not meta or r.get("route_id")!=meta[0] or r.get("direction_id")!=meta[1] or not r.get("line") or (len(meta)>3 and meta[3] and r["line"]!=meta[3]):
            quality["unmatched_context"]+=1;continue
        observed=parse_time(r["observed_at"])
        received=parse_time(receipt)
        if not timedelta(0)<=received-observed<=timedelta(minutes=10):
            quality["invalid_age"]+=1;continue
        # Scope the engine's vehicle identity to line, route and direction.
        vid=json.dumps([r["vehicle_token"],r["line"],meta[0],meta[1]],separators=(",",":"))
        buckets[minute_of(received)].append({"datetime":r["observed_at"],"id_veiculo":vid,"shape_id":sid,
           "latitude":r["latitude"],"longitude":r["longitude"]})
    engine=Engine(shapes)
    groups=defaultdict(list);passages=0;intervals=0;candidates=[]
    t=start
    while t<end:
        for vid,sid,stop,observed,available in engine.step({"minuto_utc":stamp(t),"registros":buckets[t]}):
            token,line,route,direction=json.loads(vid)
            key=(line,route,direction,sid,stop)
            past=groups[key]
            passages+=1
            # Late events are not retrospectively inserted into a previously emitted interval.
            if past and observed<=past[-1][0]:
                quality["late_passage"]+=1;continue
            if past and token==past[-1][1]:
                quality["same_vehicle"]+=1;continue
            prior=[x[2] for x in past[-6:] if x[2] is not None]
            interval=observed-past[-1][0] if past else None
            if interval is not None:
                intervals+=1
                if len(prior)>=3 and interval>=1200 and interval>=2*median(prior):
                    candidates.append({"line":line,"route_id":route,"direction_id":direction,"shape_id":sid,"stop_id":stop,
                       "interval_seconds":round(interval,2),"prior_median_seconds":round(median(prior),2),
                       "observed_at":stamp(datetime.fromtimestamp(observed,timezone.utc)),
                       "available_at":stamp(datetime.fromtimestamp(available,timezone.utc))})
            past.append((observed,token,interval))
        t+=timedelta(minutes=1)
    candidates.sort(key=lambda x:(-x["interval_seconds"],x["line"],x["stop_id"],x["observed_at"]))
    return {"kind":"operational_pilot_metrics","mode":mode,"start":stamp(start),"cutoff":stamp(end),
       "gtfs_sha256":gtfs_hash,"coverage_verified":False,"field_validated":False,"received_observations":len(rows),
       "estimated_passages":passages,"observed_intervals":intervals,"candidate_count":len(candidates),
       "candidates":candidates[:50],"quality":dict(quality+engine.counts),
       "limitations":["Bounded rolling receipt window; no final flush; warm-up resets each run.",
          "GPS-estimated crossings, not verified arrivals. No official schedule comparison.",
          "Prior-only descriptive threshold, not an incident or confirmed absence of vehicles."]}

def materialize(db,mode,cutoff,shapes,metadata,gtfs_hash,minutes=30):
    if not 5<=minutes<=60:raise ValueError("window")
    cutoff=minute_of(cutoff)
    result=replay(db,mode,cutoff-timedelta(minutes=minutes),cutoff,shapes,metadata,gtfs_hash)
    payload=json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False)
    digest=hashlib.sha256(payload.encode()).hexdigest()
    with db:
        db.execute(SCHEMA)
        db.execute("""INSERT INTO operational_materialized VALUES (?,?,?,?)
            ON CONFLICT(mode) DO UPDATE SET cutoff=excluded.cutoff,digest=excluded.digest,payload=excluded.payload
            WHERE excluded.cutoff>=operational_materialized.cutoff""",(mode,stamp(cutoff),digest,payload))
    return result

def latest(db,mode):
    row=db.execute("SELECT digest,payload FROM operational_materialized WHERE mode=?",(mode,)).fetchone()
    if row is None:return None
    digest,payload=row
    if len(payload)>512*1024 or hashlib.sha256(payload.encode()).hexdigest()!=digest:raise ValueError("materialized integrity")
    result=json.loads(payload)
    if result.get("kind")!="operational_pilot_metrics" or result.get("mode")!=mode or result.get("coverage_verified") is not False:raise ValueError("invalid materialization")
    return {**result,"materialization_sha256":digest}
