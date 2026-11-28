"""D13-D14/D17/D22/D24: retrospective candidate episodes and nominal supply, not official compliance."""
import json,statistics,math
from collections import defaultdict,Counter
from datetime import datetime
from pathlib import Path
from research.contextual_regularity import load,reference,local_s,TZ
from research.data_cycles import ARR,arrival_groups,quant
def pairs(g):
    a=sorted(g)
    return [(t,u,u-t,v,w) for (t,v),(u,w) in zip(a,a[1:]) if v!=w and u>t]
def episodes(rows,adjacent=2,tolerance=180,include_members=False):
    """Connected evidence components; same shape/service/direction/type and adjacent stop sequence."""
    parts=defaultdict(list)
    for x in rows:parts[x["context"]].append(x)
    result=[]
    for ctx,rs in parts.items():
        rs=sorted(rs,key=lambda x:(x["start"],x["end"],x["seq"]))
        parents=list(range(len(rs)));active=[]
        def root(i):
            while i!=parents[i]:
                parents[i]=parents[parents[i]];i=parents[i]
            return i
        for i,x in enumerate(rs):
            active=[j for j in active if rs[j]["end"]+tolerance>=x["start"]]
            for j in active:
                y=rs[j]
                if abs(x["seq"]-y["seq"])<=adjacent:
                    # Require both the same consecutive vehicle pair and temporal continuity.
                    if x["pair"]==y["pair"]:parents[root(j)]=root(i)
            active.append(i)
        components=defaultdict(list)
        for i,x in enumerate(rs):components[root(i)].append(x)
        for group in components.values():
            item={"context":ctx,"observations":len(group),"stops":len({x["seq"] for x in group}),"span_s":max(x["end"] for x in group)-min(x["start"] for x in group)}
            if include_members:item["member_ids"]=sorted(x["id"] for x in group)
            result.append(item)
    return result
def supply(groups,slots,lo=36000,hi=41400):
    counts=Counter();ratios=[];expected=0.;observed=0
    # Compare individual stop/shape groups, never sum as trips.
    for k,options in slots.items():
        overlaps=[(t,max(lo,a),min(hi,b),h,d) for t,a,b,h,d in options if min(hi,b)>max(lo,a)]
        if not overlaps:continue
        counts["scheduled_groups"]+=1
        overlaps.sort(key=lambda x:x[1])
        if any(x[3]<=0 or x[4] not in ("0","1") for x in overlaps) or any(a[2]>b[1] for a,b in zip(overlaps,overlaps[1:])):
            counts["ambiguous_groups"]+=1;continue
        g=groups.get(k,set())
        if len(g)<4:counts["insufficient_observed_group"]+=1;continue
        exp=sum((b-a)/h for _,a,b,h,_ in overlaps)
        obs=sum(any(a<=local_s(t)<b for _,a,b,h,_ in overlaps) for t,v in g)
        if exp<=0:continue
        counts["comparable_groups"]+=1;expected+=exp;observed+=obs;ratios.append(obs/exp)
        counts["ratio_under_half"]+=obs/exp<.5
    return {"counts":dict(counts),"observed_passage_records":observed,"nominal_expected_stop_passages":round(expected,2),"observed_to_nominal_distribution":quant(ratios),"caveat":"Expected fractional frequency exposure at stop, not scheduled departures or service compliance; selects groups with >=4 observed records, no inference for missing groups. No cross-shape combined frequency."}
def run():
    slots,_,_=load();prior=defaultdict(list);report={}
    for d in ARR:
        _,_,groups=arrival_groups(d);long=[];short=[];dual=[];updates=[];c=Counter()
        for k,g in groups.items():
            if len(g)<4:continue
            for a,b,delta,v,w in pairs(g):
                updates.append((k,delta))
                _,r=reference(slots[d].get(k),local_s(a),local_s(b))
                if r is None:continue
                _,_,_,h,direction=r
                ctx=(k[0],k[1],direction);ev={"context":ctx,"seq":int(k[3]),"start":a,"end":b,"pair":(v,w)}
                if delta>2*h:
                    long.append(ev)
                    if len(prior[k])>=3 and delta>max(1200,2*statistics.median(prior[k])):dual.append(ev)
                if delta<.5*h and delta<120:short.append(ev)
        for k,v in updates:prior[k].append(v)
        def stats(rows):
            ep=episodes(rows)
            return {"raw_observations":len(rows),"candidate_components":len(ep),"multi_stop_components":sum(x["stops"]>=3 for x in ep),"component_stops":quant([x["stops"] for x in ep]),"component_span_seconds":quant([x["span_s"] for x in ep])}
        report[d]={"nominal_long":stats(long),"dual_long":stats(dual),"short_below_half_and_2min":stats(short),"supply":supply(groups,slots[d])}
    return {"days":report,"caveat":"Offline evidence clusters, not confirmed events. Vehicle pair internal only; no IDs exported. Components use transitive adjacency and overlapping intervals; may merge/split true episodes. Short persistence is only a candidate, not independent comboio labels."}
if __name__=="__main__":
    r=run();Path("episode-supply.json").write_text(json.dumps(r,indent=2));print("EPISODE_SUPPLY:"+json.dumps(r,separators=(",",":")))
