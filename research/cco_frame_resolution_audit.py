"""Evaluate one-minute receipt frames and identity continuity; aggregate output only."""
import hashlib,json,math,gzip
from collections import Counter
from research.data_cycles import GPS,fetch,ts
from research.network_replay_cycles import batches

def distance(a,b):
    lat=(a[2]+b[2])*math.pi/360
    return math.hypot((a[1]-b[1])*111320*math.cos(lat),(a[2]-b[2])*110540)

def measure(body):
    rows=[];counts=Counter();prev={};previous_end=None;frames=[]
    for i,obj in enumerate(batches(body)):
        end=ts(obj["minuto_utc"])+60
        if previous_end is not None and end-previous_end!=60:raise ValueError("receipt timeline")
        previous_end=end
        seen={};conflicts=set()
        for r in obj["registros"]:
            t=ts(r.get("datetime"));vid=r.get("id_veiculo")
            if not vid or t is None or not end-120<=t<end:continue
            try:lon,lat=float(r["longitude"]),float(r["latitude"])
            except (TypeError,ValueError,KeyError):continue
            if not(-180<=lon<=180 and -90<=lat<=90):continue
            k=(str(r.get("modo") or ""),str(r.get("fornecedor") or ""),str(vid))
            value=(t,lon,lat,str(r.get("servico") or ""))
            old=seen.get(k)
            if old is None or t>old[0]:seen[k]=value;conflicts.discard(k)
            elif t==old[0] and value!=old:conflicts.add(k)
        valid={k:v for k,v in seen.items() if k not in conflicts}
        points=[{"longitude":round(v[1],5),"latitude":round(v[2],5),"line":v[3],"mode":k[0]} for k,v in sorted(seen.items())]
        frame={"bucket":i,"available_at_epoch":int(end),"points":points}
        # Only size estimates are emitted; never write frames with persistent identity.
        frames.append(frame)
        common=prev.keys()&valid.keys();q=Counter()
        for k in common:
            a,b=prev[k],valid[k];dt=b[0]-a[0];q["same_source_key"]+=1
            if not k[0] or not k[1] or not a[3] or not b[3]:
                q["missing_context"]+=1
                if not k[0]:q["missing_mode"]+=1
                if not k[1]:q["missing_provider"]+=1
                if not a[3] or not b[3]:q["missing_line"]+=1
            elif a[3]!=b[3]:q["line_changed"]+=1
            elif dt<=0:q["nonadvancing_observation_time"]+=1
            elif dt>120:q["gap_over_120s"]+=1
            elif distance(a,b)/dt*3.6>100:q["speed_over_100kmh"]+=1
            else:q["plausible_pair_proxy"]+=1
        counts.update(q);counts["conflicting_latest_keys"]+=len(conflicts)
        rows.append({"bucket":i,"points":len(points),"conflicting_keys":len(conflicts),**q})
        prev=valid
    if len(rows)!=90:raise ValueError("expected 90 receipt buckets")
    raw=json.dumps(frames,separators=(",",":"),sort_keys=True).encode()
    five=json.dumps(frames[::5],separators=(",",":"),sort_keys=True).encode()
    return {"kind":"historical_frame_resolution_audit","historical_only":True,"gps_sha256":GPS["21"],"frames":90,"min_points":min(r["points"] for r in rows),"max_points":max(r["points"] for r in rows),"points_total":sum(r["points"] for r in rows),"five_minute_raw_bytes":len(five),"one_minute_raw_bytes":len(raw),"five_minute_gzip_bytes":len(gzip.compress(five,mtime=0)),"one_minute_gzip_bytes":len(gzip.compress(raw,mtime=0)),"current_raw_cap_bytes":8*1024*1024,"current_packed_cap_bytes":800000,"counts":dict(counts),"per_frame":rows,"limitations":["Same source/provider/mode/vehicle key is a continuity proxy, not independently verified identity.","Plausibility threshold 100 km/h is exploratory, not a calibrated detector.","No raw IDs, trajectories, positions, or interpolation published by this audit."]}

if __name__=="__main__":
    result=measure(fetch("historico/gps-2026-11-21.jsonl.xz",GPS["21"]))
    print("FRAME_AUDIT:"+json.dumps(result,separators=(",",":"),sort_keys=True))
    with open("cco-frame-audit.json","w") as f:json.dump(result,f,indent=2)
