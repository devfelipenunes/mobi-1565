"""Hash-verified offline display assets. Never expose raw vehicle IDs or imply a live fleet."""
import base64,gzip,hashlib,io,json,math
from datetime import datetime,timezone
from functools import lru_cache
from fastapi import APIRouter,Query,HTTPException
from . import cco_network_asset,cco_positions_asset
router=APIRouter(prefix="/v1/operations/display")
SOURCE="https://github.com/devfelipenunes/mobi-1565/actions/runs/46167991571"
def unpack(asset):
    if not 0<asset.RAW_BYTES<=8*1024*1024 or len(asset.PACKED)>800000:raise ValueError("display bounds")
    with gzip.GzipFile(fileobj=io.BytesIO(base64.b64decode(asset.PACKED,validate=True))) as z:raw=z.read(asset.RAW_BYTES+1)
    if len(raw)!=asset.RAW_BYTES or hashlib.sha256(raw).hexdigest()!=asset.RAW_SHA256:raise ValueError("display integrity")
    return json.loads(raw)
def coord(p):
    return len(p)==2 and all(type(x) in (int,float) and math.isfinite(x) for x in p) and -180<=p[0]<=180 and -90<=p[1]<=90
@lru_cache(maxsize=1)
def network_asset():
    d=unpack(cco_network_asset)
    if d["schema_version"]!=1 or d["static"] is not True or d["gtfs_sha256"]!="a99f925460e7628b6eeecb9952430542c06b3e2800afa8ba7f9765fd2e6f26f1" or len(d["features"])!=961 or d["route_count"]!=494:raise ValueError("network envelope")
    if len({f["shape_id"] for f in d["features"]})!=961 or sum(len(f["coordinates"]) for f in d["features"])!=61486:raise ValueError("network counts")
    if any(not 2<=len(f["coordinates"])<=64 or not all(map(coord,f["coordinates"])) for f in d["features"]):raise ValueError("network coordinates")
    return d
@lru_cache(maxsize=1)
def positions_asset():
    d=unpack(cco_positions_asset)
    if d["schema_version"]!=1 or d["historical_only"] is not True or d["day"]!="2026-11-21" or len(d["frames"])!=18:raise ValueError("position envelope")
    for i,f in enumerate(d["frames"]):
        if f["bucket"]!=i*5 or (i and f["available_at_epoch"]-d["frames"][i-1]["available_at_epoch"]!=300) or not 2744<=len(f["points"])<=2790:raise ValueError("position frame")
        for p in f["points"]:
            if set(p)!={"longitude","latitude","line","mode"} or not coord([p["longitude"],p["latitude"]]) or not isinstance(p["line"],str) or not isinstance(p["mode"],str):raise ValueError("position data")
    return d
@router.get("/network")
def network(line:str=Query("",max_length=32),direction:str=Query("",max_length=1)):
    if direction not in ("","0","1"):raise HTTPException(400,"Invalid direction")
    d=network_asset()
    features=[{"id":f["shape_id"],"coordinates":f["coordinates"]} for f in d["features"] if not(line or direction) or any((not line or service[1]==line) and (not direction or service[2]==direction) for service in f["services"])]
    return {"kind":"gtfs_display_network","static":True,"source_run":SOURCE,"snapshot_sha256":cco_network_asset.RAW_SHA256,"line":line,"direction":direction,"route_count":d["route_count"],"total":len(features),"features":features}
@router.get("/positions")
def positions(frame:int=Query(0,ge=0,le=17),line:str=Query("",max_length=32)):
    d=positions_asset();f=d["frames"][frame];mode_map={"onibus":"bus","bus":"bus","brt":"brt","vlt":"tram","tram":"tram"}
    rows=[]
    for i,p in enumerate(f["points"]):
        if line and p["line"]!=line:continue
        row={"id":"frame-"+str(i),"longitude":p["longitude"],"latitude":p["latitude"]}
        if p["mode"].lower() in mode_map:row["mode"]=mode_map[p["mode"].lower()]
        rows.append(row)
    return {"kind":"historical_receipt_positions","historical_only":True,"source_run":SOURCE,"snapshot_sha256":cco_positions_asset.RAW_SHA256,"frame":frame,"frame_count":18,"day":d["day"],"available_at":datetime.fromtimestamp(f["available_at_epoch"],timezone.utc).isoformat(),"line":line,"total":len(rows),"points":rows}
