"""F04: causal multiple shape hypotheses, masked known IDs and conservative abstention."""
import argparse,hashlib,json,math
from collections import Counter,defaultdict
from pathlib import Path
from research.data_cycles import GPS,fetch,gtfs,index,ts
from research.network_replay_cycles import batches
from research.projected_replay import load_shapes
from research.replay_data_cycles import xy

def advance(candidates,previous,dt):
    # Cost relative to best path, so uncertainty persists across observations.
    scores={}
    for s,dist,progress in candidates:
        local=min(dist/15,4)
        if previous and 0<dt<=60:
            transitions=[]
            for old,(cost,pos) in previous.items():
                if old==s:
                    delta=progress-pos
                    penalty=0 if -35<=delta<=35*dt+50 else 5
                else:penalty=4
                transitions.append(.8*cost+penalty)
            local+=min(transitions)
        scores[s]=(local,progress)
    if scores:
        best=min(c for c,p in scores.values())
        scores={s:(c-best,p) for s,(c,p) in scores.items()}
    return scores

def select(scores,margin):
    a=sorted((c,s) for s,(c,p) in scores.items())
    return a[0][1] if a and (len(a)==1 or a[1][0]-a[0][0]>=margin) else None

def run(day):
    shapes=load_shapes(None)
    with gtfs() as z:_,meta,_=index(z)
    services=defaultdict(set);dirs={}
    for s,rs in meta.items():
        if s not in shapes:continue
        for _,d,line in rs:
            if line:services[line].add(s)
        ds={d for _,d,_ in rs if d in ("0","1")}
        if len(ds)==1:dirs[s]=next(iter(ds))
    states={};last={};counts=Counter();metrics=defaultdict(Counter)
    for obj in batches(fetch("historico/gps-2026-11-"+day+".jsonl.xz",GPS[day])):
        now=ts(obj["minuto_utc"])+60;bucket=defaultdict(list)
        for r in obj["registros"]:
            vid=r.get("id_veiculo");t=ts(r.get("datetime"));line=r.get("servico") or ""
            if not vid or int.from_bytes(hashlib.sha256(str(vid).encode()).digest()[:4],"big")%10:continue
            counts["sample_rows"]+=1
            if t is None or not 0<now-t<=120 or not line:continue
            try:lat,lon=float(r["latitude"]),float(r["longitude"]);x,y=xy(lat,lon)
            except (ValueError,TypeError,KeyError):continue
            if not(math.isfinite(x) and math.isfinite(y) and -90<=lat<=90 and -180<=lon<=180):continue
            bucket[(str(vid),t)].append((line,x,y,r.get("shape_id") or ""))
        for (vid,t),records in sorted(bucket.items(),key=lambda x:(x[0][1],x[0][0])):
            if t<=last.get(vid,-math.inf):counts["late_or_duplicate"]+=1;continue
            last[vid]=t
            features={r[:3] for r in records}
            if len(features)!=1:counts["conflicting_features"]+=1;states.pop(vid,None);continue
            line,x,y=next(iter(features));options=services.get(line,set())
            if not options:states.pop(vid,None);continue
            labels={r[3] for r in records}
            label=next(iter(labels)) if len(labels)==1 else None
            if label not in options:label=None
            group="masked" if label else "unverified"
            prior=states.get(vid);prev=prior[2] if prior and prior[0]==line else {};dt=t-prior[1] if prior else 0
            cand=[]
            for s in options:
                p=shapes[s].project(x,y,radius=60)
                if p:cand.append((s,p[0],p[1]))
            scores=advance(cand,prev,dt);states[vid]=(line,t,scores)
            direction_scores={}
            for s,(cost,pos) in scores.items():
                d=dirs.get(s)
                if d is not None:direction_scores[d]=(min(cost,direction_scores.get(d,(math.inf,0))[0]),0)
            for margin in (0,1,2,3):
                m=metrics[f"shape_margin{margin}:{group}"];m["eligible"]+=1
                pick=select(scores,margin)
                if pick is not None:
                    m["assigned"]+=1
                    if label:m["reference_match"]+=pick==label
                if label in dirs:
                    n=metrics[f"direction_margin{margin}:masked"];n["eligible"]+=1
                    d=select(direction_scores,margin)
                    if d is not None:n["assigned"]+=1;n["reference_match"]+=d==dirs[label]
    return {"day":day,"counts":dict(counts),"methods":dict(metrics),"caveat":"Same deterministic vehicle sample as earlier, but conflicting features are excluded within receipt buckets and earlier received timestamps are never revised. Multiple causal hypotheses; known ID used exclusively for evaluation. Direction reference inferred from reported ID; not independent truth. Direction selection considers only shapes with unique GTFS direction. Missing/ambiguous IDs have no accuracy label."}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("day",choices=list(GPS));r=run(p.parse_args().day);Path("multihypothesis.json").write_text(json.dumps(r,indent=2));print("MULTIHYPOTHESIS:"+json.dumps(r,separators=(",",":")))
