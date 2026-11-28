"""Single-writer, receipt-causal incremental pilot; atomic checkpoint + minute output."""
import hashlib,json
from collections import Counter
from datetime import timedelta,datetime,timezone
from statistics import median
from .operational_ingest import stamp,minute_of
from .operational_metrics import SCHEMA,MAX_ROWS
from .operational_projection import Engine
from .adapters.feeds import parse_time
from .domain import utc

STATE="""CREATE TABLE IF NOT EXISTS operational_checkpoint (
 mode TEXT PRIMARY KEY, gtfs TEXT NOT NULL, cutoff TEXT NOT NULL,
 digest TEXT NOT NULL, engine BLOB NOT NULL, history TEXT NOT NULL
)"""
BUCKETS="""CREATE TABLE IF NOT EXISTS operational_buckets (
 mode TEXT NOT NULL, cutoff TEXT NOT NULL, payload TEXT NOT NULL,
 PRIMARY KEY(mode,cutoff)
)"""
MAX_HISTORY=32*1024*1024
def encoded(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)
def digest(x):return hashlib.sha256(x).hexdigest()
def setup(db):
    db.execute(STATE);db.execute(BUCKETS);db.execute(SCHEMA)
    db.commit()

def advance(db,mode,cutoff,shapes,metadata,gtfs_hash,minutes=30,*,bootstrap=5):
    if mode not in ("bus","brt","tram") or not 5<=minutes<=60 or not 1<=bootstrap<=60:
        raise ValueError("invalid policy")
    cutoff=minute_of(cutoff)
    setup(db)
    db.execute("BEGIN IMMEDIATE")
    try:
        saved=db.execute("SELECT gtfs,cutoff,digest,engine,history FROM operational_checkpoint WHERE mode=?",(mode,)).fetchone()
        if saved:
            gtfs,last,sha,raw,history=saved
            if gtfs!=gtfs_hash:raise ValueError("GTFS changed; explicit new pilot required")
            if len(history)>MAX_HISTORY or digest(raw+history.encode())!=sha:raise ValueError("checkpoint integrity")
            engine=Engine.restore(shapes,raw,digest(raw))
            start=parse_time(last);groups=json.loads(history)
            if engine.end!=start.timestamp():raise ValueError("checkpoint offset mismatch")
            if cutoff<start or cutoff-start>timedelta(hours=1):raise ValueError("checkpoint gap requires explicit recovery")
        else:
            engine=Engine(shapes);groups={};start=cutoff-timedelta(minutes=bootstrap)
        t=start
        while t<cutoff:
            end=t+timedelta(minutes=1)
            rows=db.execute("""SELECT first_collected,payload FROM observations
              WHERE mode=? AND first_collected>=? AND first_collected<? AND observed<first_collected
              ORDER BY first_collected,fingerprint LIMIT ?""",(mode,stamp(t),stamp(end),MAX_ROWS+1)).fetchall()
            if len(rows)>MAX_ROWS:raise OverflowError("minute capacity")
            batch=[];quality=Counter()
            for receipt,raw in rows:
                r=json.loads(raw);sid=r.get("shape_id");meta=metadata.get(sid)
                if not meta or r.get("route_id")!=meta[0] or r.get("direction_id")!=meta[1] or not r.get("line") or (len(meta)>3 and meta[3] and r["line"]!=meta[3]):
                    quality["unmatched_context"]+=1;continue
                if not timedelta(0)<=parse_time(receipt)-parse_time(r["observed_at"])<=timedelta(minutes=10):
                    quality["invalid_age"]+=1;continue
                vid=encoded([r["vehicle_token"],r["line"],meta[0],meta[1]])
                batch.append({"datetime":r["observed_at"],"id_veiculo":vid,"shape_id":sid,"latitude":r["latitude"],"longitude":r["longitude"]})
            previous=engine.counts.copy()
            passages=engine.step({"minuto_utc":stamp(t),"registros":batch})
            quality.update(engine.counts-previous)
            intervals=0;candidates=[]
            for vid,sid,stop,observed,available in passages:
                token,line,route,direction=json.loads(vid)
                key=encoded([line,route,direction,sid,stop])
                past=groups.get(key,[])
                if past and observed-past[-1][0]>3600:past=[]
                if past and observed<=past[-1][0]:quality["late_passage"]+=1;continue
                if past and token==past[-1][1]:quality["same_vehicle"]+=1;continue
                prior=[x[2] for x in past if x[2] is not None]
                interval=observed-past[-1][0] if past else None
                if interval is not None:
                    intervals+=1
                    if len(prior)>=3 and interval>=1200 and interval>=2*median(prior):
                        candidates.append({"line":line,"route_id":route,"direction_id":direction,"shape_id":sid,"stop_id":stop,
                         "interval_seconds":round(interval,2),"prior_median_seconds":round(median(prior),2),
                         "observed_at":stamp(datetime.fromtimestamp(observed,timezone.utc)),
                         "available_at":stamp(datetime.fromtimestamp(available,timezone.utc))})
                groups[key]=(past+[[observed,token,interval]])[-6:]
            groups={k:v for k,v in groups.items() if v[-1][0]>=end.timestamp()-3600}
            if len(groups)>100000:raise OverflowError("group state capacity")
            candidates.sort(key=lambda x:(-x["interval_seconds"],x["line"],x["stop_id"],x["observed_at"]))
            bucket={"received_observations":len(rows),"estimated_passages":len(passages),"observed_intervals":intervals,
              "candidate_count":len(candidates),"candidates":candidates[:50],"quality":dict(quality)}
            db.execute("INSERT INTO operational_buckets VALUES (?,?,?)",(mode,stamp(end),encoded(bucket)))
            t=end
        raw,_=engine.checkpoint();history=encoded(groups)
        if len(history)>MAX_HISTORY:raise OverflowError("group state size")
        db.execute("INSERT OR REPLACE INTO operational_checkpoint VALUES (?,?,?,?,?,?)",
          (mode,gtfs_hash,stamp(cutoff),digest(raw+history.encode()),raw,history))
        window=cutoff-timedelta(minutes=minutes)
        rows=db.execute("SELECT cutoff,payload FROM operational_buckets WHERE mode=? AND cutoff>? AND cutoff<=? ORDER BY cutoff",
           (mode,stamp(window),stamp(cutoff))).fetchall()
        totals=Counter();quality=Counter();candidates=[]
        for _,payload in rows:
            obj=json.loads(payload)
            for name in ("received_observations","estimated_passages","observed_intervals","candidate_count"):totals[name]+=obj[name]
            quality.update(obj["quality"]);candidates+=obj["candidates"]
        candidates.sort(key=lambda x:(-x["interval_seconds"],x["line"],x["stop_id"],x["observed_at"]))
        result={"kind":"operational_pilot_metrics","mode":mode,"start":stamp(parse_time(rows[0][0])-timedelta(minutes=1)) if rows else stamp(cutoff),
          "cutoff":stamp(cutoff),"gtfs_sha256":gtfs_hash,"coverage_verified":False,"field_validated":False,
          **{k:totals[k] for k in ("received_observations","estimated_passages","observed_intervals","candidate_count")},
          "candidates":candidates[:50],"quality":dict(quality),"processed_minutes":len(rows),
          "limitations":["Durable incremental pilot; receipt-minute window, not verified fleet coverage.",
             "GPS-estimated crossings; prior-only descriptive threshold, not confirmed incident.",
             "Missing receipt buckets do not establish absence of vehicles."]}
        payload=encoded(result)
        db.execute("INSERT OR REPLACE INTO operational_materialized VALUES (?,?,?,?)",(mode,stamp(cutoff),digest(payload.encode()),payload))
        db.execute("DELETE FROM operational_buckets WHERE mode=? AND cutoff<=?",(mode,stamp(cutoff-timedelta(hours=1))))
        db.commit()
        return result
    except BaseException:
        db.rollback();raise
