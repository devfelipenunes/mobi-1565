"""F02/F08: controlled receipt-delay/dropout stress; no operational labels."""
import argparse,gzip,io,json,math
from collections import Counter,defaultdict
from pathlib import Path
from research.contextual_regularity import load,reference,local_s
from research.data_cycles import fetch,ts,quant
from research.replay_data_cycles import EXAMPLES,xy
from research.projected_replay import load_shapes,replay

def perturb(minutes,scenario):
    """Preserve the observation timestamps; alter only the receipt stream."""
    out=[dict(minuto_utc=x["minuto_utc"],registros=[]) for x in minutes]
    for i,obj in enumerate(minutes):
        if scenario=="burst_loss" and 30<=i<40:continue
        dest=i+2 if scenario=="burst_delay" and 30<=i<40 else i
        if dest<len(out):out[dest]["registros"].extend(obj["registros"])
    return out

def index_events(events,keys):
    result=defaultdict(list)
    for (vid,s,stop),rs in events.items():
        if (s,stop) in keys:result[s,stop].extend((t,a,vid) for t,a in rs)
    return result

def decide(minutes,shapes,keys,events,clean,grace,strict,reset_after_loss=False):
    counts=Counter();lead=[];delays=[];active={};issued=set();fresh_history=[];epoch={};shape_ids={k[0] for k in keys}
    for obj in minutes:
        now=ts(obj["minuto_utc"])+60;fresh=defaultdict(set)
        for r in obj["registros"]:
            t=ts(r.get("datetime"));s=r.get("shape_id");v=r.get("id_veiculo")
            if not v or s not in shapes or t is None or not 0<now-t<=120:continue
            try:x,y=xy(r["latitude"],r["longitude"])
            except (KeyError,ValueError,TypeError):continue
            if math.isfinite(x) and math.isfinite(y) and shapes[s].project(x,y,radius=60):fresh[s].add(v)
        fresh_history.append(fresh);fresh_history=fresh_history[-3:]
        if reset_after_loss:
            for s in shape_ids:
                if len(fresh[s])<2:epoch[s]=now
        for k,options in keys.items():
            counts["stop_minutes"]+=1
            available=[(t,a,v) for t,a,v in events.get(k,[]) if t<=a<=now]
            last=max(available)[0] if available else None
            coverage=len(fresh[k[0]])>=2
            if strict:coverage=coverage and len(fresh_history)==3 and all(len(f.get(k[0],()))>=2 for f in fresh_history)
            ref=reference(options,local_s(last),local_s(now))[1] if last is not None else None
            # After loss, never reuse a last passage from before the latest poor bucket.
            # A new, observed and available crossing is required before evaluating a gap.
            needs_recovery=reset_after_loss and k[0] in epoch and (last is None or last<=epoch[k[0]])
            if needs_recovery:counts["recovery_abstention"]+=1
            if last is None or not coverage or ref is None or needs_recovery:
                counts["abstained"]+=1
                if k in active:counts["suspended"]+=1;active.pop(k)
                continue
            counts["eligible"]+=1;limit=max(600,2*ref[3])
            if now-last<=limit+grace:
                if k in active:counts["closed_or_revised"]+=1;active.pop(k)
                continue
            counts["candidate_minutes"]+=1
            if active.get(k)==last:continue
            if k in active:counts["closed_or_revised"]+=1
            active[k]=last
            if (k,last) in issued:counts["repeat_suppressed"]+=1;continue
            issued.add((k,last));counts["unique_starts"]+=1;delays.append(now-last-limit)
            # Evaluation only, never used above: compare with unperturbed reconstruction.
            ref_times=[t for t,a,v in clean.get(k,[]) if t<=now]
            clean_last=max(ref_times) if ref_times else None
            if clean_last is None:counts["reference_indeterminate"]+=1
            elif now-clean_last<=limit:counts["reference_not_overdue"]+=1
            elif any(t>now for t,a,v in clean.get(k,[])):
                counts["reference_overdue_and_next_seen"]+=1
                lead.append(min(t for t,a,v in clean[k] if t>now)-now)
            else:counts["reference_overdue_censored"]+=1
    assert counts["stop_minutes"]==counts["eligible"]+counts["abstained"]
    assert counts["unique_starts"]==sum(counts[k] for k in ("reference_indeterminate","reference_not_overdue","reference_overdue_and_next_seen","reference_overdue_censored"))
    return {"counts":dict(counts),"threshold_delay_s":quant(delays),"lead_s":quant(lead)}

def run(line):
    gh,_=EXAMPLES[line]
    with gzip.GzipFile(fileobj=io.BytesIO(fetch("exemplos/linha-"+line+"/gps.jsonl.gz",gh))) as f:raw=f.read(64*1024*1024+1)
    if len(raw)>64*1024*1024:raise ValueError("cap")
    minutes=[json.loads(x) for x in raw.splitlines() if x];shapes=load_shapes(line);slots,_,_=load();lookup=defaultdict(list)
    for k,v in slots["21"].items():
        if k[0]==line and k[1] in shapes:lookup[k[1],k[2]].append(v)
    keys={k:rs[0] for k,rs in lookup.items() if len(rs)==1}
    clean=index_events(replay(minutes,shapes,30,flush=False)[0],keys);out={}
    for scenario in ("original","burst_loss","burst_delay"):
        stream=perturb(minutes,scenario)
        events=index_events(replay(stream,shapes,30,flush=False)[0],keys)
        for grace,strict,reset in ((0,False,False),(60,True,False),(0,False,True),(60,True,True)):
            out[f"{scenario}:{grace}:{int(strict)}:{int(reset)}"]=decide(stream,shapes,keys,events,clean,grace,strict,reset)
    return {"line":line,"cases":out,"caveat":"Clean reconstruction is a GPS-derived comparison proxy, not independent truth. Grace delays the rule; strict coverage is three receipt buckets with two distinct fresh vehicles on shape, not completeness at a stop. Burst loss deletes ten receipt buckets; burst delay shifts those buckets two minutes. Epoch reset invalidates pre-outage last passage and requires a new observed passage after the last weak bucket. Evaluation uses clean reconstruction only after decisions; no production claims."}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("line",choices=list(EXAMPLES));r=run(p.parse_args().line);Path("gap-recovery.json").write_text(json.dumps(r,indent=2));print("GAP_RECOVERY:"+json.dumps(r,separators=(",",":")))
