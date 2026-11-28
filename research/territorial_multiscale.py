"""R18: pre-specified resolution sensitivity and forward ranking with explicit attrition."""
import json,math
from collections import defaultdict,Counter
from pathlib import Path
from research.data_cycles import ARR,gtfs,table,arrival_groups
from research.contextual_regularity import load,reference,local_s
from research.episode_supply import pairs
from research.territorial_recurrence import new,add,cell

def qualified(v,n):return v["n"]>=n and len(v["stops"])>=3
def ranked(data,k=20):
    return sorted(data,key=lambda x:(-data[x]["long"]/data[x]["n"],x))[:k]
def forward(train_days,held,n):
    # Population selected exclusively from training; held-out missing data counted as attrition.
    keys=set.intersection(*(set(d) for d in train_days))
    keys={k for k in keys if all(qualified(d[k],n) for d in train_days)}
    train={k:{"n":sum(d[k]["n"] for d in train_days),"long":sum(d[k]["long"] for d in train_days)} for k in keys}
    top=set(ranked(train));eligible={k for k in keys if k in held and qualified(held[k],n)}
    def report(group):
        g=group&eligible;total=sum(held[k]["n"] for k in g);long=sum(held[k]["long"] for k in g)
        return {"train_groups":len(group),"heldout_comparable":len(g),"heldout_missing_or_insufficient":len(group-g),"intervals":total,"long":long,"rate":round(long/total,6) if total else None}
    future=set(ranked({k:held[k] for k in eligible}))
    return {"top":report(top),"other":report(keys-top),"top20_overlap":len(top&future),"heldout_new_eligible":sum(qualified(v,n) and k not in keys for k,v in held.items())}
def run():
    slots,_,_=load()
    with gtfs() as z:
        coords={}
        for r in table(z,"stops.txt"):
            try:a,b=float(r["stop_lat"]),float(r["stop_lon"])
            except (KeyError,ValueError,TypeError):continue
            if math.isfinite(a) and math.isfinite(b) and -90<=a<=90 and -180<=b<=180:coords[r["stop_id"]]=(a,b)
    resolutions=(500,1000,2000);bins=(0,30,60)
    grids={(r,b):{} for r in resolutions for b in bins};summary={}
    for d in ARR:
        _,_,groups=arrival_groups(d);current={k:defaultdict(new) for k in grids};c=Counter()
        for k,g in groups.items():
            if len(g)<4:continue
            for a,b,delta,_,_ in pairs(g):
                _,ref=reference(slots[d].get(k),local_s(a),local_s(b))
                if ref is None:continue
                c["valid"]+=1
                if k[2] not in coords:c["missing_coords"]+=1;continue
                c["joined"]+=1;is_long=delta>2*ref[3]
                c["long"]+=is_long
                for (r,width),data in current.items():
                    key=cell(*coords[k[2]],size=r)
                    if width:key=(*key,int(local_s(a)//(width*60)))
                    add(data[key],k[2],k[0],is_long)
        for key,data in current.items():grids[key][d]=data
        summary[d]=dict(c)
    assert sum(d["joined"] for d in summary.values())==102387
    variants={}
    for (r,b),days in grids.items():
        for n in (20,50):
            key=f"{r}m:{b}min:min{n}"
            variants[key]={"07_to_14":forward([days["07"]],days["14"],n),"07_14_to_21":forward([days["07"],days["14"]],days["21"],n)}
    return {"days":summary,"variants":variants,"caveat":"Approximate cells, start-time bins, minimum 3 stops. All 18 variants predefined; no tuning using evaluation windows. Training-selected population and explicit attrition, held-out rates conditional on comparable groups. Same three Saturdays; no new external validation, independent passenger impact or geographic neighborhood claims."}
if __name__=="__main__":
    r=run();Path("multiscale.json").write_text(json.dumps(r,indent=2));print("MULTISCALE:"+json.dumps(r,separators=(",",":")))
