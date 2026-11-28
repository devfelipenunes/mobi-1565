"""Reproducible per-line metrics and short-interval members; historical challenge only."""
import base64,gzip,hashlib,json,statistics
from collections import Counter,defaultdict
from pathlib import Path
from research.data_cycles import ARR,GTFS,arrival_groups,gtfs,table
from research.contextual_regularity import load,reference,local_s,ewt
from research.episode_supply import pairs,episodes

def stable(parts):
    return hashlib.sha256(json.dumps(parts,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()[:24]

def build():
    slots,_,_=load();results=[];components=[];members=[];summaries=[]
    for day in ARR:
        _,_,groups=arrival_groups(day);stats=defaultdict(Counter);bands=defaultdict(list);short=[];short_rows={};total=Counter()
        for k,g in sorted(groups.items()):
            if len(g)<4:continue
            for a,b,delta,v,w in pairs(g):
                category,r=reference(slots[day].get(k),local_s(a),local_s(b));total[category]+=1
                if r is None:continue
                tid,lo,hi,nominal,direction=r;key=(k[0],direction);s=stats[key];s["eligible"]+=1;s["long"]+=delta>2*nominal
                bands[(key,k,tid,lo,hi,nominal)].append(delta)
                if delta<.5*nominal and delta<120:
                    s["short"]+=1;id=stable(["short",day,*k,direction,a,b])
                    assert id not in short_rows
                    short_rows[id]={"id":id,"stop_id":k[2],"stop_sequence":int(k[3]),"start_epoch":a,"end_epoch":b,"interval_s":delta,"nominal_s":nominal}
                    short.append({"context":(k[0],k[1],direction),"seq":int(k[3]),"start":a,"end":b,"pair":(v,w),"id":id})
        for (key,k,tid,lo,hi,nominal),values in sorted(bands.items()):
            if len(values)<3:continue
            weight=sum(values);s=stats[key];s["ewt_strata"]+=1;s["ewt_intervals"]+=len(values);s["ewt_weight"]+=weight;s["ewt_weighted_sum"]+=ewt(values,nominal)*weight/60
        supply_counts=Counter()
        for k,options in sorted(slots[day].items()):
            overlaps=sorted([(t,max(36000,a),min(41400,b),h,d) for t,a,b,h,d in options if min(41400,b)>max(36000,a)],key=lambda x:x[1])
            if not overlaps:continue
            supply_counts["scheduled"]+=1
            if any(x[3]<=0 or x[4] not in ("0","1") for x in overlaps) or any(a[2]>b[1] for a,b in zip(overlaps,overlaps[1:])) or len({x[4] for x in overlaps})!=1:
                supply_counts["ambiguous"]+=1;continue
            key=(k[0],overlaps[0][4]);s=stats[key];s["supply_scheduled"]+=1;g=groups.get(k,set())
            if len(g)<4:s["supply_insufficient"]+=1;supply_counts["insufficient"]+=1;continue
            expected=sum((b-a)/h for _,a,b,h,_ in overlaps)
            observed=sum(any(a<=local_s(t)<b for _,a,b,h,_ in overlaps) for t,v in g)
            if expected<=0:raise ValueError("invalid exposure")
            s["supply_comparable"]+=1;s["supply_below_half"]+=observed/expected<.5;s["supply_expected"]+=expected;s["supply_observed"]+=observed
            supply_counts["comparable"]+=1;supply_counts["below_half"]+=observed/expected<.5
        eps=episodes(short,include_members=True)
        for e in eps:
            ids=e.pop("member_ids");line,shape,direction=e.pop("context");id=stable(["short_episode",*ids]);s=stats[(line,direction)];s["short_components"]+=1;s["short_multistop"]+=e["stops"]>=3
            xs=[short_rows[i] for i in ids]
            components.append({"id":id,"date":"2026-11-"+day,"line":line,"shape_id":shape,"direction":direction,**e,"start_epoch":min(x["start_epoch"] for x in xs),"end_epoch":max(x["end_epoch"] for x in xs)})
            members.extend({"episode_id":id,**x} for x in xs)
        for (line,direction),s in sorted(stats.items()):
            results.append({"date":"2026-11-"+day,"line":line,"direction":direction,"eligible":s["eligible"],"long":s["long"],"short":s["short"],"short_components":s["short_components"],"short_multistop":s["short_multistop"],"ewt_strata":s["ewt_strata"],"ewt_intervals":s["ewt_intervals"],"ewt_weighted_minutes":round(s["ewt_weighted_sum"]/s["ewt_weight"],4) if s["ewt_weight"] else None,"supply_scheduled":s["supply_scheduled"],"supply_comparable":s["supply_comparable"],"supply_insufficient":s["supply_insufficient"],"supply_below_half":s["supply_below_half"],"supply_expected":round(s["supply_expected"],4),"supply_observed":s["supply_observed"]})
        summaries.append({"date":"2026-11-"+day,"reference":dict(total),"short":len(short),"short_components":len(eps),"supply":dict(supply_counts)})
    assert sum(x["eligible"] for x in results)==102387
    assert sum(x["long"] for x in results)==4274
    assert len(members)==10954 and len(components)==2105
    assert len({x["id"] for x in members})==len(members) and len({x["id"] for x in components})==len(components)
    assert sum(x["ewt_intervals"] for x in results)==27501+29085+28013
    return {"schema_version":1,"kind":"historical_operational_detail","historical_only":True,"source_sha256":{"gtfs":GTFS,"arrivals":ARR},"summary":summaries,"line_metrics":results,"short_episodes":sorted(components,key=lambda x:(x["date"],-x["observations"],x["id"])),"short_members":sorted(members,key=lambda x:(x["episode_id"],x["start_epoch"],x["id"])),"limitations":["Short intervals are not confirmed bunching.","Supply is nominal stop-passage exposure, not trips or fleet. Ambiguous multi-direction groups excluded.","EWT time-weighted eligible strata, not passenger wait. No raw vehicle IDs."]}

if __name__=="__main__":
    d=build()
    raw=json.dumps(d,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
    packed=gzip.compress(raw,mtime=0)
    Path("operational-detail.json.gz").write_bytes(packed)
    # Smaller line metrics are transportable independently; full short members are retained as artifact.
    summary={k:v for k,v in d.items() if k!="short_members"}
    raw_summary=json.dumps(summary,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
    encoded=base64.b64encode(gzip.compress(raw_summary,mtime=0)).decode()
    print("DETAIL_META:"+json.dumps({"line_metrics":len(d["line_metrics"]),"short_episodes":len(d["short_episodes"]),"short_members":len(d["short_members"]),"raw_sha256":hashlib.sha256(raw).hexdigest(),"summary_sha256":hashlib.sha256(raw_summary).hexdigest(),"summary_bytes":len(raw_summary),"encoded_length":len(encoded)},separators=(",",":")))
    if len(encoded)>600000:raise ValueError("summary size")
    for i in range(0,len(encoded),1000):print("DETAIL_PACK:"+encoded[i:i+1000])
