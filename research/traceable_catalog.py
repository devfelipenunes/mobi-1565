"""R08/R11: reproduce exact candidate catalog and traceable episodes, with deterministic packed evidence."""
import base64,gzip,hashlib,json
from collections import defaultdict
from pathlib import Path
from research.investigation_catalog import candidate,run as catalog_run
from research.contextual_regularity import load,reference,local_s
from research.data_cycles import ARR,arrival_groups
from research.episode_supply import pairs,episodes

def build():
    catalog=catalog_run();by_id={x["id"]:x for x in catalog["items"]}
    slots,_,_=load();history=defaultdict(list);components=[]
    for day in ARR:
        _,_,groups=arrival_groups(day);updates=[];long=[];dual=[]
        for k,g in groups.items():
            if len(g)<4:continue
            for a,b,delta,v,w in pairs(g):
                updates.append((k,delta));_,ref=reference(slots[day].get(k),local_s(a),local_s(b))
                if ref is None:continue
                x=candidate(day,k,ref,a,b,history.get(k,[]))
                if not x:continue
                assert by_id[x["id"]]==x
                ev={"context":(k[0],k[1],ref[4]),"seq":int(k[3]),"start":a,"end":b,"pair":(v,w),"id":x["id"]}
                long.append(ev)
                if x["dual_reference"]:dual.append(ev)
        for k,v in updates:history[k].append(v)
        for kind,rows in (("nominal_long",long),("dual_long",dual)):
            for e in episodes(rows,include_members=True):
                members=e.pop("member_ids");line,shape,direction=e.pop("context")
                obs=[by_id[i] for i in members]
                identity=hashlib.sha256((kind+":"+":".join(members)).encode()).hexdigest()[:24]
                components.append({"id":identity,"kind":kind,"date":"2026-11-"+day,"line":line,"shape_id":shape,"direction_id":direction,**e,"member_ids":members,"start_utc":min(x["start_utc"] for x in obs),"end_utc":max(x["end_utc"] for x in obs),"max_ratio":max(x["ratio"] for x in obs),"state":"retrospective_component"})
    components.sort(key=lambda e:(e["kind"],-e["observations"],-e["max_ratio"],e["id"]))
    for kind,expected,total in (("nominal_long",891,4274),("dual_long",283,1560)):
        subset=[e for e in components if e["kind"]==kind]
        ids=[i for e in subset for i in e["member_ids"]]
        assert len(subset)==expected and len(ids)==total and len(set(ids))==total
        assert set(ids)=={x["id"] for x in catalog["items"] if kind=="nominal_long" or x["dual_reference"]}
    catalog["episodes"]=components
    catalog["schema_version"]=2
    catalog["limitations"].append("Nominal and dual episode sets overlap; never sum them as unique real incidents. Connected components depend on grouping parameters (2 stop sequences, 180 seconds).")
    return catalog

def pack(catalog):
    raw=json.dumps(catalog,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
    compressed=gzip.compress(raw,mtime=0)
    return raw,compressed
if __name__=="__main__":
    r=build();raw,compressed=pack(r)
    Path("traceable-catalog.json").write_bytes(raw)
    Path("traceable-catalog.json.gz").write_bytes(compressed)
    # Bounded, reproducible transport of PUBLIC derived aggregate/candidate data only.
    encoded=base64.b64encode(compressed).decode()
    if len(encoded)>700000:raise ValueError("packed evidence too large")
    print("TRACE_META:"+json.dumps({"items":len(r["items"]),"rankings":len(r["rankings"]),"episodes":len(r["episodes"]),"raw_sha256":hashlib.sha256(raw).hexdigest(),"gzip_sha256":hashlib.sha256(compressed).hexdigest(),"encoded_length":len(encoded),"raw_bytes":len(raw)},separators=(",",":")))
    for i in range(0,len(encoded),1000):print("TRACE_PACK:"+encoded[i:i+1000])
