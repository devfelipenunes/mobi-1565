"""F04/F07: masked-ID comparison; known GPS shape ID is a noisy reference, not truth."""
import argparse,hashlib,json,math
from collections import Counter,defaultdict
from pathlib import Path
from research.data_cycles import GPS,fetch,gtfs,index,ts
from research.network_replay_cycles import batches
from research.projected_replay import load_shapes
from research.replay_data_cycles import xy
def choose(candidates,margin=15):
    ranked=sorted(candidates,key=lambda x:(x[1],x[0]))
    if not ranked:return None
    if len(ranked)>1 and ranked[1][1]-ranked[0][1]<margin:return None
    return ranked[0]
def run(day):
    shapes=load_shapes(None)
    with gtfs() as z:_,meta,_=index(z)
    service=defaultdict(set);directions={}
    for s,rs in meta.items():
        if s not in shapes:continue
        for route,d,line in rs:
            if line:service[line].add(s)
        dirs={d for _,d,_ in rs if d in ("0","1")}
        if len(dirs)==1:directions[s]=next(iter(dirs))
    body=fetch("historico/gps-2026-11-"+day+".jsonl.xz",GPS[day])
    seen=set();last={};state={};deviation={};counts=Counter();metrics=defaultdict(Counter);selected=set()
    for obj in batches(body):
        now=ts(obj["minuto_utc"])+60;bucket=[]
        for r in obj["registros"]:
            vid=r.get("id_veiculo")
            if not vid or int.from_bytes(hashlib.sha256(str(vid).encode()).digest()[:4],"big")%10:continue
            selected.add(vid);counts["sample_rows"]+=1
            t=ts(r.get("datetime"));line=r.get("servico") or "";known=r.get("shape_id") or ""
            if t is None or not 0<now-t<=120 or not line:counts["invalid_or_stale"]+=1;continue
            try:lat,lon=float(r["latitude"]),float(r["longitude"]);x,y=xy(lat,lon)
            except (KeyError,TypeError,ValueError,OverflowError):counts["invalid_coord"]+=1;continue
            if not(math.isfinite(x) and math.isfinite(y) and -90<=lat<=90 and -180<=lon<=180):counts["invalid_coord"]+=1;continue
            bucket.append((t,str(vid),line,known,x,y))
        # Stable ordering inside receipt bucket; timestamps already processed are never rewritten.
        for t,vid,line,known,x,y in sorted(bucket):
            key=(vid,t)
            if key in seen:counts["duplicate"]+=1;continue
            seen.add(key)
            if t<=last.get(vid,-math.inf):counts["late"]+=1;continue
            last[vid]=t
            options=service.get(line,set())
            if not options:counts["no_service_shapes"]+=1;continue
            label=known if known in options else None
            stratum="masked_known" if label else "unverified_missing_or_mismatch"
            counts[stratum]+=1
            # Never use known ID or GTFS direction as a feature.
            candidates=[]
            for s in options:
                p=shapes[s].project(x,y,radius=60)
                if p:candidates.append((s,p[0],p[1]))
            if not candidates:counts["no_spatial_candidate"]+=1
            nearest=min(candidates,key=lambda x:(x[1],x[0])) if candidates else None
            spatial=choose(candidates)
            prev=state.get(vid);adjusted=[]
            for s,dist,d in candidates:
                cost=dist
                if prev and prev[0]==line and 0<t-prev[1]<=60:
                    if prev[2]!=s:cost+=12
                    elif not -100<=d-prev[3]<=35*(t-prev[1])+100:cost+=30
                adjusted.append((s,cost,d))
            temporal=choose(adjusted)
            if temporal:state[vid]=(line,t,temporal[0],temporal[2])
            elif prev and (prev[0]!=line or t-prev[1]>60):state.pop(vid,None)
            for name,p in (("nearest",nearest),("margin15",spatial),("continuity_margin15",temporal)):
                m=metrics[name+":"+stratum];m["eligible"]+=1
                if p is None:m["abstained"]+=1;continue
                m["assigned"]+=1
                if label:
                    m["exact_shape_reference_match"]+=p[0]==label
                    if p[0] in directions and label in directions:
                        m["direction_comparable"]+=1;m["direction_reference_match"]+=directions[p[0]]==directions[label]
            # Separate deviation signal uses reported shape only; no claim of actual route deviation.
            if label:
                counts["reported_shape_evaluable"]+=1
                off=shapes[label].project(x,y,radius=60) is None
                if off:
                    counts["off_reported_shape_points"]+=1
                    old=deviation.get(vid)
                    if old and old[0]==line and old[1]==label and 0<t-old[3]<=60:
                        start,n,flag=old[2],old[4]+1,old[5]
                    else:start,n,flag=t,1,False
                    if n>=3 and t-start>=30 and not flag:
                        counts["persistent_off_shape_starts"]+=1;flag=True
                    deviation[vid]=(line,label,start,t,n,flag)
                else:deviation.pop(vid,None)
            else:deviation.pop(vid,None)
    return {"day":day,"sampled_vehicles":len(selected),"counts":dict(counts),"methods":{k:dict(v) for k,v in metrics.items()},"caveat":"Deterministic ~10% vehicle sample, receipt-causal fresh unique timestamps; known IDs masked for inference. Reference ID may be wrong; agreement not independent map-match accuracy. Missing-ID assignments have no label. Service-conditioned candidates; no inference for missing line. Off-shape persistence may be GPS error, wrong ID or authorized deviation. No incident labels."}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("day",choices=list(GPS));r=run(p.parse_args().day);Path("shape-recovery.json").write_text(json.dumps(r,indent=2));print("SHAPE_RECOVERY:"+json.dumps(r,separators=(",",":")))
