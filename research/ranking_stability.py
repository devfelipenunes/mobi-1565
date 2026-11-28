"""F01/F03/F05/F06: ranking stability and episode sensitivity on observed intervals."""
import json,itertools,statistics
from collections import defaultdict,Counter
from pathlib import Path
from research.contextual_regularity import load,reference,local_s
from research.data_cycles import ARR,arrival_groups,quant
from research.episode_supply import pairs,episodes

def top(scores,k=20):
    return set(sorted(scores,key=lambda x:(-scores[x],x))[:k])
def jaccard(a,b):
    return len(a&b)/len(a|b) if a or b else None
def score(rows,factor):
    return sum(x>factor for x in rows)/len(rows)
def run():
    slots,_,_=load();days={};episode_report={}
    for d in ARR:
        _,_,groups=arrival_groups(d);by=defaultdict(list);long=[];short=[]
        for k,g in groups.items():
            if len(g)<4:continue
            for a,b,delta,v,w in pairs(g):
                _,r=reference(slots[d].get(k),local_s(a),local_s(b))
                if r is None:continue
                _,_,_,h,direction=r
                by[(k[0],direction)].append(delta/h)
                ev={"context":(k[0],k[1],direction),"seq":int(k[3]),"start":a,"end":b,"pair":(v,w)}
                if delta>2*h:long.append(ev)
                if delta<.5*h and delta<120:short.append(ev)
        days[d]={k:rs for k,rs in by.items() if len(rs)>=20}
        results={}
        for label,rows in (("long",long),("short",short)):
            variants={}
            for adj,tol in ((1,60),(1,180),(2,180),(3,300)):
                ep=episodes(rows,adjacent=adj,tolerance=tol)
                variants[f"{adj}stops_{tol}s"]={"components":len(ep),"persistent_3stops":sum(x["stops"]>=3 for x in ep)}
            results[label]={"raw":len(rows),"variants":variants}
        episode_report[d]=results
    common=set.intersection(*(set(d) for d in days.values()))
    factors={}
    for f in (1.5,2,2.5,3):
        scores={d:{k:score(days[d][k],f) for k in common} for d in days}
        ranks={d:top(s) for d,s in scores.items()}
        train={k:score(days["07"][k]+days["14"][k],f) for k in common}
        future=scores["21"];prior=top(train)
        other=set(common)-prior
        factors[str(f)]={"pairwise_top20_jaccard":{a+"-"+b:round(jaccard(ranks[a],ranks[b]),4) for a,b in itertools.combinations(days,2)},"train_top20_vs_21_jaccard":round(jaccard(prior,ranks["21"]),4),"heldout_mean_rate_prior_top20":round(statistics.mean(future[k] for k in prior),4),"heldout_mean_rate_other":round(statistics.mean(future[k] for k in other),4) if other else None,"prior_top20_with_positive_rate_21":sum(future[k]>0 for k in prior),"all_group_rates_21":quant(list(future.values()))}
    return {"eligible_line_directions":{d:len(x) for d,x in days.items()},"common_line_directions":len(common),"thresholds":factors,"episode_sensitivity":episode_report,"caveat":"Same line-direction population with >=20 eligible intervals per day; ranking by rate, not passenger impact. Common population selected retrospectively, prior ranking uses only days 07/14, holdout 21. Ties deterministic by service/direction. Three Saturdays only. Episode counts are connected components, not true labels."}
if __name__=="__main__":
    r=run();Path("ranking.json").write_text(json.dumps(r,indent=2));print("RANKING:"+json.dumps(r,separators=(",",":")))
