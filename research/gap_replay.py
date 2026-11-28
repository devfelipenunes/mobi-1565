"""F02/F08: minute-causal open-gap proxy replay on five public example lines."""
import argparse,gzip,io,json,math
from collections import defaultdict,Counter
from pathlib import Path
from research.contextual_regularity import load,reference,local_s
from research.data_cycles import fetch,ts,quant
from research.replay_data_cycles import EXAMPLES,xy
from research.projected_replay import load_shapes,replay

def run(line,day="21"):
    gh,_=EXAMPLES[line]
    with gzip.GzipFile(fileobj=io.BytesIO(fetch("exemplos/linha-"+line+"/gps.jsonl.gz",gh))) as f:raw=f.read(64*1024*1024+1)
    if len(raw)>64*1024*1024:raise ValueError("cap")
    minutes=[json.loads(x) for x in raw.splitlines() if x];shapes=load_shapes(line)
    slots,_,_=load();lookup=defaultdict(list)
    for k,v in slots[day].items():
        if k[0]==line and k[1] in shapes:lookup[(k[1],k[2])].append((k,v))
    keys={k:v[0][1] for k,v in lookup.items() if len(v)==1}
    excluded=len(lookup)-len(keys)
    events,_=replay(minutes,shapes,30,flush=False)
    by=defaultdict(list)
    for (vid,s,stop),rs in events.items():
        if (s,stop) in keys:
            by[(s,stop)].extend((t,a,vid) for t,a in rs)
    counts=Counter();lead=[];offline_closed=[];delays=[];starts={}
    # Coverage proxy requires two fresh distinct vehicles on same shape with spatial fit
    # in the CURRENT receipt bucket. It is not proof of completeness at the stop.
    for obj in minutes:
        now=ts(obj["minuto_utc"])+60;fresh=defaultdict(set)
        for r in obj["registros"]:
            t=ts(r.get("datetime"));s=r.get("shape_id");vid=r.get("id_veiculo")
            if not vid or not s or s not in shapes or t is None or not 0<now-t<=120:continue
            try:x,y=xy(r["latitude"],r["longitude"])
            except (KeyError,ValueError,TypeError):continue
            if math.isfinite(x) and math.isfinite(y) and shapes[s].project(x,y,radius=60):fresh[s].add(vid)
        for k,options in keys.items():
            counts["stop_minutes"]+=1
            observed=by.get(k,[]);available=[(t,a,v) for t,a,v in observed if t<=a<=now]
            if not available:counts["no_prior_passage"]+=1;starts.pop(k,None);continue
            last=max(available)
            if len(fresh[k[0]])<2:counts["coverage_abstention"]+=1;starts.pop(k,None);continue
            _,ref=reference(options,local_s(last[0]),local_s(now))
            if not ref:counts["reference_abstention"]+=1;starts.pop(k,None);continue
            counts["eligible_stop_minutes"]+=1
            limit=max(600,2*ref[3])
            if now-last[0]<=limit:counts["normal_stop_minutes"]+=1;starts.pop(k,None);continue
            counts["candidate_stop_minutes"]+=1
            if starts.get(k)==last[0]:continue
            starts[k]=last[0];counts["candidate_starts"]+=1
            delays.append(now-last[0]-limit)
            later_observed=[t for t,a,v in observed if last[0]<t<=now and a>now]
            if later_observed:counts["late_passage_already_occurred"]+=1;continue
            future=[t for t,a,v in observed if t>now]
            if future:lead.append(min(future)-now);counts["before_next_reconstructed_passage"]+=1
            else:counts["right_censored"]+=1
    return {"line":line,"minutes":len(minutes),"excluded_repeated_stop_keys":excluded,"counts":dict(counts),"delay_after_rule_threshold_s":quant(delays),"lead_before_next_reconstructed_passage_s":quant(lead),"caveat":"Past availability only for decisions; future events used solely retrospective evaluation. Current bucket >=2 spatially matched vehicles is a weak coverage proxy, not proof of complete GPS or no bus. Candidate starts may repeat after abstention. No independent labels or true alert accuracy; right-censored not counted as correct. Calendar for public example date Nov21."}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("line",choices=list(EXAMPLES));r=run(p.parse_args().line);Path("gap.json").write_text(json.dumps(r,indent=2));print("GAP_REPLAY:"+json.dumps(r,separators=(",",":")))
