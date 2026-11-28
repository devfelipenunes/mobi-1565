"""Materialize member coordinates and denominator-aware territorial cells from pinned public inputs."""
import base64,gzip,hashlib,json,math
from collections import Counter,defaultdict
from pathlib import Path
from research.operational_detail import build
from research.data_cycles import ARR,GTFS,gtfs,table,arrival_groups
from research.contextual_regularity import load,reference,local_s
from research.episode_supply import pairs

def materialize():
    d=build()
    with gtfs() as z:
        coords={r["stop_id"]:[float(r["stop_lon"]),float(r["stop_lat"])] for r in table(z,"stops.txt") if r.get("stop_lon") and r.get("stop_lat")}
    used={x["stop_id"] for x in d["short_members"]}
    points={k:coords[k] for k in sorted(used) if k in coords and all(map(math.isfinite,coords[k])) and -180<=coords[k][0]<=180 and -90<=coords[k][1]<=90}
    slots,_,_=load();cells=[];coverage=[];sx=111320*math.cos(math.radians(-22.92));sy=110540
    for day in ARR:
        _,_,groups=arrival_groups(day);grid=defaultdict(lambda:{"eligible":0,"long":0,"short":0,"stops":set(),"lines":set()});cov=defaultdict(Counter)
        for k,g in sorted(groups.items()):
            if len(g)<4:continue
            for a,b,delta,_,_ in pairs(g):
                category,r=reference(slots[day].get(k),local_s(a),local_s(b));cov[k[0]][category]+=1
                if r is None or k[2] not in coords:continue
                lon,lat=coords[k[2]]
                if not all(map(math.isfinite,(lon,lat))) or not(-180<=lon<=180 and -90<=lat<=90):continue
                ix=math.floor((lon+43.25)*sx/1000);iy=math.floor((lat+22.92)*sy/1000);v=grid[ix,iy]
                v["eligible"]+=1;v["long"]+=delta>2*r[3];v["short"]+=delta<.5*r[3] and delta<120;v["stops"].add(k[2]);v["lines"].add(k[0])
        for (ix,iy),v in sorted(grid.items()):
            cells.append({"id":f"{ix}:{iy}","date":"2026-11-"+day,"longitude":-43.25+(ix+.5)*1000/sx,"latitude":-22.92+(iy+.5)*1000/sy,"eligible":v["eligible"],"long":v["long"],"short":v["short"],"distinct_stops":len(v["stops"]),"distinct_lines":len(v["lines"])})
        for line,c in sorted(cov.items()):
            coverage.append({"date":"2026-11-"+day,"line":line,"total":sum(c.values()),"valid":c["valid"],"no_key":c["no_key"],"outside_band":c["outside_band"],"ambiguous":c["ambiguous"]})
    assert len(d["short_members"])==10954 and sum(x["total"] for x in coverage)==123111 and sum(x["valid"] for x in coverage)==102387
    assert sum(x["eligible"] for x in cells)<=102387
    return {"schema_version":1,"kind":"historical_operational_drilldown","historical_only":True,"sources":d["source_sha256"],"members":d["short_members"],"coordinates":points,"cells":cells,"coverage":coverage}

if __name__=="__main__":
    d=materialize();raw=json.dumps(d,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode();blob=gzip.compress(raw,mtime=0);encoded=base64.b64encode(blob).decode()
    assert len(raw)<6*1024*1024 and len(encoded)<1500000
    Path("operational-drilldown.json.gz").write_bytes(blob)
    print("DRILL_META:"+json.dumps({"members":len(d["members"]),"coordinates":len(d["coordinates"]),"cells":len(d["cells"]),"coverage":len(d["coverage"]),"mapped_intervals":sum(x["eligible"] for x in d["cells"]),"mapped_long":sum(x["long"] for x in d["cells"]),"raw_bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"encoded_length":len(encoded)},separators=(",",":")))
    for i in range(0,len(encoded),1000):print("DRILL_PACK:"+encoded[i:i+1000])
