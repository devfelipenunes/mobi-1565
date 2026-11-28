"""Display-only GTFS polyline inventory, bounded simplification and aggregate receipt snapshots."""
import json,hashlib,math,base64,gzip
from collections import defaultdict
from pathlib import Path
from research.data_cycles import gtfs,table,GTFS,GPS,fetch,ts
from research.network_replay_cycles import batches

def build_network():
    with gtfs() as z:
        routes={r["route_id"]:r["route_short_name"] for r in table(z,"routes.txt")}
        links=defaultdict(set)
        for r in table(z,"trips.txt"):
            if r.get("shape_id") and r["route_id"] in routes:
                links[r["shape_id"]].add((r["route_id"],routes[r["route_id"]],r.get("direction_id","")))
        pts=defaultdict(list)
        for r in table(z,"shapes.txt"):
            if r["shape_id"] not in links:continue
            p=(float(r["shape_pt_lon"]),float(r["shape_pt_lat"]))
            if not all(map(math.isfinite,p)) or not(-180<=p[0]<=180 and -90<=p[1]<=90):raise ValueError("coordinate")
            pts[r["shape_id"]].append((int(r["shape_pt_sequence"]),p))
    features=[];original=0
    for k,rows in sorted(pts.items()):
        rows=sorted(rows);points=[p for _,p in rows];original+=len(points)
        if len(points)<2:continue
        # Display-only deterministic sampling, maximum 64 vertices, endpoints retained.
        indices=sorted({round(i*(len(points)-1)/min(63,len(points)-1)) for i in range(min(64,len(points)))})
        features.append({"shape_id":k,"services":sorted(links[k]),"coordinates":[[round(points[i][0],5),round(points[i][1],5)] for i in indices]})
    return {"schema_version":1,"static":True,"gtfs_sha256":GTFS,"route_count":len(routes),"shapes_linked":len(links),"shapes_renderable":len(features),"original_vertices":original,"display_vertices":sum(len(x["coordinates"]) for x in features),"features":features,"limitation":"Display-only downsampled GTFS polylines, not suitable for distance, ETA or routing."}

def build_positions():
    # Independent fixed receipt-bucket sample; no trajectory interpolation or raw vehicle ID published.
    rows=[]
    for i,obj in enumerate(batches(fetch("historico/gps-2026-11-21.jsonl.xz",GPS["21"]))):
        if i%5:continue
        end=ts(obj["minuto_utc"])+60;seen={}
        for r in obj["registros"]:
            t=ts(r.get("datetime"));vid=r.get("id_veiculo")
            if not vid or t is None or not end-120<=t<end:continue
            try: lon,lat=float(r["longitude"]),float(r["latitude"])
            except (TypeError,ValueError,KeyError):continue
            if not(-180<=lon<=180 and -90<=lat<=90):continue
            k=(str(r.get("modo") or ""),str(r.get("fornecedor") or ""),str(vid))
            if k not in seen or t>seen[k][0]:seen[k]=(t,lon,lat,str(r.get("servico") or ""))
        pts=[{"longitude":round(v[1],5),"latitude":round(v[2],5),"line":v[3],"mode":k[0]} for k,v in sorted(seen.items())]
        rows.append({"bucket":i,"available_at_epoch":int(end),"points":pts})
    return {"schema_version":1,"historical_only":True,"gps_sha256":GPS["21"],"day":"2026-11-21","frames":rows,"limitation":"One latest valid observation per provider/mode/vehicle in selected receipt bucket; no active fleet count, no persistent identity, no interpolation."}

def emit(name,d):
    raw=json.dumps(d,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
    if len(raw)>16*1024*1024:raise ValueError("snapshot size")
    Path(name+".json").write_bytes(raw)
    meta={k:v for k,v in d.items() if k not in ("features","frames")}
    if "frames" in d:meta["frame_counts"]=[len(f["points"]) for f in d["frames"]]
    packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
    print(name+"_META:"+json.dumps(meta|{"sha256":hashlib.sha256(raw).hexdigest(),"raw_bytes":len(raw),"encoded_length":len(packed)}))
    # Transport only the compressed, anonymized display snapshots in bounded chunks.
    for i in range(0,len(packed),2000):print(name+"_PACK:"+packed[i:i+2000])
if __name__=="__main__":
    import sys
    if len(sys.argv)==1 or sys.argv[1]=="network":emit("cco-network",build_network())
    if len(sys.argv)==1 or sys.argv[1]=="positions":emit("cco-positions",build_positions())
