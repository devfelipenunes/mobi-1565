"""R13: source consistency and blinded review packets, not independent operational labels."""
import csv,gzip,hashlib,io,json,statistics
from collections import Counter,defaultdict
from datetime import datetime,timezone
from pathlib import Path
from research.data_cycles import ARR,fetch,ts
from research.contextual_regularity import load,reference,local_s
def ident(parts):
    return hashlib.sha256(json.dumps(parts,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()[:24]
def choose(rows,n,salt):
    return sorted(rows,key=lambda r:hashlib.sha256((salt+r["id"]).encode()).hexdigest())[:n]
def observed(day):
    body=fetch("historico/chegadas-observadas-2026-11-"+day+".csv.gz",ARR[day])
    with gzip.GzipFile(fileobj=io.BytesIO(body)) as f:raw=f.read(64*1024*1024+1)
    if len(raw)>64*1024*1024:raise ValueError("arrival cap")
    groups=defaultdict(set)
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        k=tuple(r[x] for x in ("servico","shape_id","stop_id","stop_sequence"))
        t=ts(r["chegada_observada"])
        if t is not None and all(k) and r["id_veiculo"]:groups[k].add((t,r["id_veiculo"]))
    return groups
def iso(x):return datetime.fromtimestamp(x,timezone.utc).isoformat()
def run():
    from mobility.investigation import _catalog
    snapshot,ids,episodes=_catalog();slots,_,_=load();history=defaultdict(list);audit=Counter();pack=[];key=[];daily={}
    for day in ARR:
        day_date="2026-11-"+day;groups=observed(day);expected={i for i,x in ids.items() if x["date"]==day_date};verified=set();controls=[];updates=[]
        for k,g in groups.items():
            if len(g)<4:continue
            ordered=sorted(g)
            for i in range(1,len(ordered)):
                a,v=ordered[i-1];b,w=ordered[i]
                if v==w or b<=a:continue
                delta=b-a;updates.append((k,delta))
                _,ref=reference(slots[day].get(k),local_s(a),local_s(b))
                if ref is None:continue
                _,_,_,h,direction=ref
                audit["nominal_valid"]+=1
                if delta>2*h:
                    i=ident([day,*k,direction,a,b])
                    x=ids.get(i)
                    if x is None:raise ValueError("candidate missing")
                    prior=history.get(k,[]);med=statistics.median(prior) if len(prior)>=3 else None
                    assert x["interval_s"]==delta and x["nominal_s"]==h and x["source_sha256"]==ARR[day]
                    assert x["prior_median_s"]==med and x["prior_intervals"]==len(prior)
                    assert x["dual_reference"]==(med is not None and delta>max(1200,2*med))
                    verified.add(i)
                elif .8*h<=delta<=2*h:
                    i=ident(["control",day,*k,direction,a,b])
                    controls.append({"id":i,"date":day_date,"line":k[0],"shape_id":k[1],"stop_id":k[2],"stop_sequence":k[3],"direction_id":direction,"start_utc":iso(a),"end_utc":iso(b),"interval_s":delta,"nominal_s":h,"source_sha256":ARR[day]})
        assert verified==expected
        for k,v in updates:history[k].append(v)
        strata={"nominal_only":[ids[i] for i in verified if not ids[i]["dual_reference"]],"dual":[ids[i] for i in verified if ids[i]["dual_reference"]],"control":controls}
        sizes={}
        for label,rows in strata.items():
            sample=choose(rows,12,day+label);sizes[label]=len(sample)
            for r in sample:
                rid=ident(["review",r["id"]]);fields=("date","line","shape_id","stop_id","stop_sequence","direction_id","start_utc","end_utc","interval_s","nominal_s","source_sha256")
                pack.append({"review_id":rid,"unit":"interval","evidence":{f:r[f] for f in fields},"review_status":"","rationale":"","external_reference":""})
                key.append({"review_id":rid,"catalog_rule_stratum":label,"source_id":r["id"]})
        # Episode samples are separate review units; do not mix with interval accuracy.
        for kind in ("nominal_long","dual_long"):
            rows=[e for e in episodes.values() if e["date"]==day_date and e["kind"]==kind]
            sample=choose(rows,8,day+kind);sizes[kind]=len(sample)
            for e in sample:
                rid=ident(["review-episode",e["id"]])
                fields=("date","line","shape_id","direction_id","start_utc","end_utc","interval_s","nominal_s","stop_id","stop_sequence","source_sha256")
                pack.append({"review_id":rid,"unit":"component","evidence":[{f:ids[i][f] for f in fields} for i in e["member_ids"]],"review_status":"","rationale":"","external_reference":""})
                key.append({"review_id":rid,"catalog_rule_stratum":kind,"source_id":e["id"]})
        daily[day]={"verified_candidates":len(verified),"control_pool":len(controls),"review_samples":sizes}
    pack.sort(key=lambda x:x["review_id"]);key.sort(key=lambda x:x["review_id"])
    assert len({x["review_id"] for x in pack})==len(pack)==len(key)
    assert sum(x["verified_candidates"] for x in daily.values())==4274 and audit["nominal_valid"]==102387
    Path("review-packet.json").write_text(json.dumps({"schema_version":1,"units":pack,"instructions":"Review evidence consistency separately from operational truth. Mark supported/contradicted/indeterminate; cite independent evidence for any field claim. No actual labels prefilled."},indent=2))
    Path("review-rule-key.json").write_text(json.dumps({"warning":"Rule strata for sampling only; not operational ground truth. Do not provide to blinded reviewer before review.","units":key},indent=2))
    return {"days":daily,"verified_candidates":4274,"eligible_intervals":audit["nominal_valid"],"review_units":len(pack),"interval_review_units":sum(x["unit"]=="interval" for x in pack),"component_review_units":sum(x["unit"]=="component" for x in pack),"independent_labels":0,"caveat":"Source consistency check uses same original GPS-derived passage file and nominal reference logic. Control is within a rule range, not a confirmed negative incident. Review sample is deterministic stratified, not prevalence representative. Components can overlap and must be reviewed separately. No operational precision/recall until independent evidence and labels are obtained."}
if __name__=="__main__":
    result=run();Path("review-summary.json").write_text(json.dumps(result,indent=2));print("REVIEW_PROTOCOL:"+json.dumps(result,separators=(",",":")))
