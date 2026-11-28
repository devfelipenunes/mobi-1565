"""Build reviewable historical candidate evidence, not official alerts."""
import hashlib,json,statistics
from collections import Counter,defaultdict
from datetime import datetime,timezone
from pathlib import Path
from research.contextual_regularity import load,reference,local_s
from research.data_cycles import ARR,arrival_groups
from research.episode_supply import pairs

def iso(t):return datetime.fromtimestamp(t,timezone.utc).isoformat()
def candidate(day,k,ref,a,b,prior):
    tid,lo,hi,h,direction=ref;delta=b-a
    if delta<=2*h:return None
    med=statistics.median(prior) if len(prior)>=3 else None
    dual=med is not None and delta>max(1200,2*med)
    stable=json.dumps([day,*k,direction,a,b],separators=(",",":"))
    return {"id":hashlib.sha256(stable.encode()).hexdigest()[:24],"date":"2026-11-"+day,"line":k[0],"shape_id":k[1],"stop_id":k[2],"stop_sequence":k[3],"direction_id":direction,"start_utc":iso(a),"end_utc":iso(b),"interval_s":delta,"nominal_s":h,"ratio":round(delta/h,4),"prior_median_s":med,"prior_intervals":len(prior),"dual_reference":dual,"state":"retrospective_candidate","source_sha256":ARR[day]}

def run():
    slots,_,_=load();history=defaultdict(list);days=[];items=[];ranks=[]
    for day in ARR:
        _,_,groups=arrival_groups(day);updates=[];line_stats=defaultdict(Counter);day_items=[]
        for k,g in groups.items():
            if len(g)<4:continue
            for a,b,delta,_,_ in pairs(g):
                updates.append((k,delta));_,ref=reference(slots[day].get(k),local_s(a),local_s(b))
                if ref is None:continue
                stats=line_stats[k[0],ref[4]];stats["eligible"]+=1
                x=candidate(day,k,ref,a,b,history.get(k,[]))
                if x:
                    day_items.append(x);stats["nominal_long"]+=1;stats["dual_long"]+=x["dual_reference"]
        for k,v in updates:history[k].append(v)
        for (line,direction),c in sorted(line_stats.items()):
            if c["eligible"]<20:continue
            ranks.append({"date":"2026-11-"+day,"line":line,"direction_id":direction,"eligible_intervals":c["eligible"],"nominal_long":c["nominal_long"],"dual_long":c["dual_long"],"nominal_long_rate":round(c["nominal_long"]/c["eligible"],6)})
        days.append({"date":"2026-11-"+day,"nominal_long":len(day_items),"dual_long":sum(x["dual_reference"] for x in day_items),"line_direction_groups_min20":sum(c["eligible"]>=20 for c in line_stats.values())})
        # All candidate observations retained in artifact; not grouped episodes.
        items.extend(day_items)
    items.sort(key=lambda x:(not x["dual_reference"],-x["ratio"],x["id"]))
    ranks.sort(key=lambda x:(x["date"],-x["nominal_long_rate"],x["line"],x["direction_id"]))
    assert len(items)==4274 and sum(x["dual_reference"] for x in items)==1560
    assert len({x["id"] for x in items})==len(items)
    return {"schema_version":1,"kind":"historical_investigation_catalog","days":days,"items":items,"rankings":ranks,"limitations":["Intervals are individual observations, not unique episodes.","Nominal frequency comparison on eligible GPS-derived passages, not official service compliance.","Historical baselines use earlier Saturdays only.","No raw vehicle identifiers, confirmed violations or live warnings.","Rankings require at least 20 comparable intervals and are not passenger-weighted."]}
if __name__=="__main__":
    r=run();Path("investigation-catalog.json").write_text(json.dumps(r,separators=(",",":")),encoding="utf-8")
    print("INVESTIGATION_CATALOG:"+json.dumps({"days":r["days"],"items":len(r["items"]),"rankings":len(r["rankings"]),"dual":sum(x["dual_reference"] for x in r["items"]),"size_bytes":Path("investigation-catalog.json").stat().st_size},separators=(",",":")))
