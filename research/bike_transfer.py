import json, urllib.request
def get(url, cap=32*1024*1024):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"mobi-1565-research/0.3"}),timeout=25) as r:b=r.read(cap+1)
    if len(b)>cap:raise ValueError("size limit")
    return b
def emit(p):print(json.dumps(p,ensure_ascii=False,indent=2))

import math
def plan(rows,nearest,budget=80,truck_capacity=10):
    b={k:v[0] for k,v in rows.items()};moves=[];km=0
    donors={k:max(0,v[0]-math.ceil(v[1]*.65)) for k,v in rows.items()}
    needs={k:min(v[2],max(0,max(3,math.ceil(v[1]*.25))-v[0])) for k,v in rows.items()}
    while budget>0:
        pairs=[(math.hypot((rows[a][3]-rows[z][3])*111,(rows[a][4]-rows[z][4])*102),a,z) for a in donors if donors[a]>0 for z in needs if needs[z]>0 and z!=a]
        if not pairs:break
        d,a,z=min(pairs) if nearest else min(pairs,key=lambda p:(p[1],p[2]))
        n=min(donors[a],needs[z],budget,truck_capacity);donors[a]-=n;needs[z]-=n;b[a]-=n;b[z]+=n;budget-=n;km+=d;moves.append(n)
    return {"transferred":sum(moves),"trips":len(moves),"straight_line_trip_km":round(km,2),"empty_before":sum(v[0]==0 for v in rows.values()),"empty_after":sum(v==0 for v in b.values()),"remaining_deficit":sum(needs.values()),"conserved":sum(b.values())==sum(v[0] for v in rows.values())}
def main():
    root="https://riodejaneiro.publicbikesystem.net/customer/gbfs/v3.0/"
    i={r["station_id"]:r for r in json.loads(get(root+"station_information"))["data"]["stations"]};s=json.loads(get(root+"station_status"))["data"]["stations"];rows={}
    for r in s:
        a=i.get(r["station_id"],{});n=r.get("num_vehicles_available");d=r.get("num_docks_available");cap=a.get("capacity")
        if all(type(x) is int for x in (n,d,cap)) and n>=0 and d>=0 and cap>0 and n+d<=cap and all(r.get(k) for k in ("is_installed","is_renting","is_returning")):
            rows[r["station_id"]]=(n,cap,d,a["lat"],a["lon"])
    emit({"stations":len(rows),"baseline":plan(rows,False),"nearest":plan(rows,True),"assumptions":{"transfer_budget":80,"truck_capacity":10,"distance":"straight-line only"},"caveat":"Hypothetical independent transfers, not a dispatch-ready route or measured impact."})
if __name__=="__main__":main()
