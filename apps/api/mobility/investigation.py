"""Bounded, read-only historical investigation evidence. No external I/O."""
import base64,gzip,hashlib,io,json
from collections import Counter
from copy import deepcopy
from functools import lru_cache
from .evidence_policy import classify, episode_review
from .capability_evidence import capability_evidence
from .investigation_snapshot import RAW_SHA256,GZIP_SHA256,RAW_BYTES,SOURCE_RUN,PACKED

@lru_cache(maxsize=1)
def _catalog():
    if not 0<RAW_BYTES<=4*1024*1024 or len(PACKED)>700000:raise ValueError("evidence size")
    blob=base64.b64decode(PACKED,validate=True)
    if hashlib.sha256(blob).hexdigest()!=GZIP_SHA256:raise ValueError("compressed evidence integrity")
    with gzip.GzipFile(fileobj=io.BytesIO(blob)) as f:raw=f.read(RAW_BYTES+1)
    if len(raw)!=RAW_BYTES or hashlib.sha256(raw).hexdigest()!=RAW_SHA256:raise ValueError("evidence integrity")
    d=json.loads(raw)
    if d["schema_version"]!=2 or d["kind"]!="historical_investigation_catalog":raise ValueError("evidence schema")
    ids={x["id"]:x for x in d["items"]};episodes={x["id"]:x for x in d["episodes"]}
    if len(ids)!=len(d["items"]) or len(episodes)!=len(d["episodes"]):raise ValueError("duplicate IDs")
    if len(ids)!=4274 or len(episodes)!=1174 or len(d["rankings"])!=528:raise ValueError("unexpected cardinality")
    for kind,expected in (("nominal_long",set(ids)),("dual_long",{k for k,x in ids.items() if x["dual_reference"]})):
        members=[]
        for e in episodes.values():
            if e["kind"]!=kind:continue
            if len(e["member_ids"])!=e["observations"]:raise ValueError("member count")
            for i in e["member_ids"]:
                x=ids[i]
                if any(x[k]!=e[k] for k in ("date","line","shape_id","direction_id")):raise ValueError("episode context mismatch")
                members.append(i)
        if len(members)!=len(expected) or set(members)!=expected:raise ValueError("partition")
    # Derived support labels do not change the packed source or its SHA.
    for row in ids.values():
        row["support"]=classify(row)
    for episode in episodes.values():
        episode["support"]=episode_review(episode,[ids[i] for i in episode["member_ids"]])
    return d,ids,episodes

def _meta(d):
    return {"schema_version":2,"kind":d["kind"],"source_run":SOURCE_RUN,"snapshot_sha256":RAW_SHA256,"limitations":deepcopy(d["limitations"]),"historical_only":True}

def reference_coverage(day=None):
    evidence=capability_evidence()
    days=[d for d in evidence["days"] if day is None or d["date"]==day]
    return {"scope":"all_eligible_intervals_in_selected_days_not_line_filter","days":[d["date"] for d in days],
            "intervals":sum(d["intervals"] for d in days),
            "nominal_reference":sum(d["nominal_reference"]["valid"] for d in days),
            "source_run":evidence["source_runs"][0]}

def overview():
    d,_,_=_catalog()
    return {**_meta(d),"days":deepcopy(d["days"]),"observations":len(d["items"]),"rankings":len(d["rankings"]),"components":dict(Counter(x["kind"] for x in d["episodes"]))}

def page(collection,offset=0,limit=25,day=None,line=None,direction=None,kind=None,dual_only=False,episode_id=None,order=None,stop_id=None):
    if collection not in ("items","episodes","rankings") or not 0<=offset<=100000 or not 1<=limit<=100:raise ValueError("invalid page")
    d,_,episodes=_catalog()
    if episode_id is not None:
        if collection!="items" or episode_id not in episodes:return None
        members=set(episodes[episode_id]["member_ids"])
    else:members=None
    rows=[x for x in d[collection] if (day is None or x["date"]==day) and (line is None or x["line"]==line) and (direction is None or x["direction_id"]==direction) and (kind is None or x.get("kind")==kind) and (not dual_only or x.get("dual_reference") is True) and (members is None or x["id"] in members) and (stop_id is None or x.get("stop_id")==stop_id)]
    if collection=="episodes" and kind=="nominal_long":
        order={"dual_multistop_review":0,"dual_limited_review":1,"nominal_review":2,"indeterminate":3}
        rows.sort(key=lambda x:order[x["support"]])
    if order=="review" and collection=="items" and episode_id is None:
        priority={"dual_supported":0,"nominal_only_history_disagrees":1,"nominal_only_no_history":2,"nominal_only_insufficient_history":3,"indeterminate":4}
        rows.sort(key=lambda x:(priority.get(x["support"],4),-x["ratio"],x["id"]))
    # Summary pages do not include potentially large member arrays; dedicated endpoint pages members.
    data=deepcopy(rows[offset:offset+limit])
    if collection=="episodes":
        for x in data:x.pop("member_ids")
    return {**_meta(d),"support_policy":"R19-history3-stops3","reference_coverage":reference_coverage(episodes[episode_id]["date"] if episode_id else day),"episode_id":episode_id,"collection":collection,"total":len(rows),"offset":offset,"limit":limit,"has_more":offset+limit<len(rows),"items":data}

def detail(collection,identifier):
    d,items,episodes=_catalog()
    x=(items if collection=="items" else episodes if collection=="episodes" else {}).get(identifier)
    if x is None:return None
    result=deepcopy(x)
    if collection=="episodes":result.pop("member_ids")
    return {**_meta(d),"item":result}

def candidate_stop_counts(day=None,line=None,dual_only=False,direction=None):
    d,_,_=_catalog()
    counts=Counter(x["stop_id"] for x in d["items"] if (day is None or x["date"]==day) and (line is None or x["line"]==line) and (not dual_only or x["dual_reference"]) and (direction is None or str(x["direction_id"])==direction))
    return counts,sum(counts.values())
