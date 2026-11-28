"""R12: geographic recurrence by observed stop and interval start time; no passenger estimates."""
import json,math,statistics
from collections import defaultdict,Counter
from pathlib import Path
from research.data_cycles import ARR,gtfs,table,arrival_groups
from research.contextual_regularity import load,reference,local_s
from research.episode_supply import pairs
from research.replay_data_cycles import xy
def cell(lat,lon,size=1000):
    x,y=xy(lat,lon)
    return (math.floor(x/size),math.floor(y/size))
def new():return {"n":0,"long":0,"stops":set(),"lines":set()}
def add(v,stop,line,is_long):
    v["n"]+=1;v["long"]+=is_long;v["stops"].add(stop);v["lines"].add(line)
def qualifies(v):return v["n"]>=20 and len(v["stops"])>=3
def rank(data,k=20):
    return set(sorted(data,key=lambda q:(-data[q]["long"]/data[q]["n"],q))[:k])
def compare(days):
    common=set.intersection(*(set(d) for d in days.values()))
    common={k for k in common if all(qualifies(d[k]) for d in days.values())}
    train={k:{"n":days["07"][k]["n"]+days["14"][k]["n"],"long":days["07"][k]["long"]+days["14"][k]["long"]} for k in common}
    held={k:days["21"][k] for k in common}
    prior=rank(train);future=rank(held)
    def rate(keys):
        n=sum(held[k]["n"] for k in keys)
        return {"groups":len(keys),"intervals":n,"long":sum(held[k]["long"] for k in keys),"rate":round(sum(held[k]["long"] for k in keys)/n,6) if n else None}
    return {"eligible_per_day":{d:sum(qualifies(v) for v in data.values()) for d,data in days.items()},"common":len(common),"persistent_positive_all_3":sum(all(days[d][k]["long"]>0 for d in days) for k in common),"top20_overlap":len(prior&future),"top20_prior_heldout":rate(prior),"other_heldout":rate(common-prior)}
def run():
    slots,_,_=load()
    with gtfs() as z:
        coords={}
        for r in table(z,"stops.txt"):
            try:lat,lon=float(r["stop_lat"]),float(r["stop_lon"])
            except (KeyError,ValueError,TypeError):continue
            if math.isfinite(lat) and math.isfinite(lon) and -90<=lat<=90 and -180<=lon<=180:coords[r["stop_id"]]=(lat,lon)
    spatial={};joint={};summary={};rows=[]
    for d in ARR:
        _,_,groups=arrival_groups(d);s=defaultdict(new);j=defaultdict(new);c=Counter()
        for k,g in groups.items():
            if len(g)<4:continue
            for a,b,delta,_,_ in pairs(g):
                _,r=reference(slots[d].get(k),local_s(a),local_s(b))
                if r is None:continue
                c["nominal_valid"]+=1
                if k[2] not in coords:c["missing_coordinates"]+=1;continue
                p=cell(*coords[k[2]]);bin_id=int(local_s(a)//1800);long=delta>2*r[3]
                add(s[p],k[2],k[0],long);add(j[(*p,bin_id)],k[2],k[0],long);c["joined"]+=1;c["long"]+=long
        spatial[d]=s;joint[d]=j;summary[d]=dict(c)
        for key,v in j.items():
            if qualifies(v):
                rows.append({"date":"2026-11-"+d,"grid_x":key[0],"grid_y":key[1],"interval_start_halfhour_local":key[2],"intervals":v["n"],"long":v["long"],"distinct_stops":len(v["stops"]),"distinct_lines":len(v["lines"])})
    assert sum(x["nominal_valid"] for x in summary.values())==102387
    rows.sort(key=lambda x:(x["date"],x["grid_x"],x["grid_y"],x["interval_start_halfhour_local"]))
    return {"days":summary,"spatial":compare(spatial),"spatiotemporal":compare(joint),"rows":rows,"caveat":"Approximate local 1km grid centered on coordinate transform in replay_data_cycles.xy, not official neighborhoods. Counts are stop-level intervals assigned to start-time cohorts, not unique journeys or passengers. Groups require >=20 intervals and >=3 stops in each of three windows for recurrence; retrospective common population. Prior ranking 7+14 vs 21, no field labels or generalization to other weeks."}
if __name__=="__main__":
    r=run();Path("territorial-recurrence.json").write_text(json.dumps(r,separators=(",",":")));print("TERRITORIAL:"+json.dumps({k:v for k,v in r.items() if k!="rows"},separators=(",",":")))
