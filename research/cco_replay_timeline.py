"""Receipt-causal historical timeline. Aggregate only; no warning, absence or fleet inference."""
import json,hashlib
from pathlib import Path
from datetime import datetime,timezone
from research.data_cycles import GPS,GTFS,fetch,ts
from research.network_replay_cycles import batches
from research.projected_replay import load_shapes
from research.incremental_replay import Engine

DAY="21"
def iso(t):return datetime.fromtimestamp(t,timezone.utc).isoformat()
def timeline(body,shapes,limit=None):
    engine=Engine(shapes,watermark=30,ttl=1800)
    rows=[];cum=0
    for i,obj in enumerate(batches(body)):
        if limit is not None and i>=limit:break
        end=ts(obj["minuto_utc"])+60
        out=engine.step(obj)
        if any(not (x[3]<=x[4]==end) for x in out):raise ValueError("future evidence")
        cum+=len(out)
        rows.append({"bucket":i,"available_at":iso(end),"received_records":len(obj["registros"]),"estimated_passages_available":len(out),"cumulative_estimated_passages":cum})
    return rows

def build():
    body=fetch("historico/gps-2026-11-"+DAY+".jsonl.xz",GPS[DAY]);shapes=load_shapes(None)
    rows=timeline(body,shapes)
    if len(rows)!=90:raise ValueError("unexpected receipt window")
    for limit in (15,30,60):
        if timeline(body,shapes,limit)!=rows[:limit]:raise ValueError("prefix mismatch")
    return {"schema_version":1,"historical_only":True,"day":"2026-11-"+DAY,"kind":"receipt_causal_aggregate_replay","gps_sha256":GPS[DAY],"gtfs_sha256":GTFS,"watermark_s":30,"prefix_checks":[15,30,60],"frames":rows,"limitations":["GPS records are received observations, not distinct active buses.","Passages are estimated by GPS projection, not field truth.","No open-gap detector, alert, passenger count or operational coverage claim."]}

if __name__=="__main__":
    r=build();raw=json.dumps(r,separators=(",",":"),sort_keys=True).encode();Path("cco-replay-timeline.json").write_bytes(raw)
    print("CCO_REPLAY_SHA:"+hashlib.sha256(raw).hexdigest())
    print("CCO_REPLAY_JSON:"+raw.decode())
