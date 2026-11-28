"""Hash-verified offline display assets. Never expose raw vehicle IDs or imply a live fleet."""
import base64,gzip,hashlib,io,json,math
from datetime import datetime,timezone
from functools import lru_cache
from fastapi import APIRouter,Query,HTTPException
from .snapshot_files import verified_raw
from . import cco_network_asset,cco_positions_asset
from . import cco_minute_asset_0,cco_minute_asset_1,cco_minute_asset_2,cco_minute_asset_3,cco_minute_asset_4
MINUTE_ASSETS=(cco_minute_asset_0,cco_minute_asset_1,cco_minute_asset_2,cco_minute_asset_3,cco_minute_asset_4)
MINUTE_SOURCE="https://github.com/devfelipenunes/mobi-1565/actions/runs/46181143855"
MINUTE_GPS_SHA="9508e348a320bb05ba73cd47b373ef94f89abfe5489e488a2c89f3a5bb9e9869"
router=APIRouter(prefix="/v1/operations/display")
SOURCE="https://github.com/devfelipenunes/mobi-1565/actions/runs/46167991571"
def unpack(asset):
    raw=verified_raw(asset.PACKED,asset.RAW_SHA256,asset.RAW_BYTES,8*1024*1024,800000)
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

@lru_cache(maxsize=1)
def minute_segment(segment:int):
    if type(segment) is not int or not 0<=segment<5:raise ValueError("segment")
    asset=MINUTE_ASSETS[segment]
    # Bundled independently; legacy external snapshot directories need no new files.
    d=json.loads(verified_raw(asset.PACKED,asset.RAW_SHA256,asset.RAW_BYTES,8*1024*1024,800000,directory=""))
    if d["schema_version"]!=1 or d["historical_only"] is not True or d["day"]!="2026-11-21" or d["gps_sha256"]!=MINUTE_GPS_SHA or d["segment"]!=segment or len(d["frames"])!=18:raise ValueError("minute envelope")
    start=int(datetime(2026,11,21,13,1,tzinfo=timezone.utc).timestamp())
    for j,f in enumerate(d["frames"]):
        bucket=segment*18+j
        if f["bucket"]!=bucket or f["available_at_epoch"]!=start+60*bucket or not 2721<=len(f["points"])<=2790:raise ValueError("minute frame")
        for p in f["points"]:
            if not isinstance(p,list) or len(p)!=4 or not coord(p[:2]) or not isinstance(p[2],str) or not isinstance(p[3],str):raise ValueError("minute point")
    return d

@router.get("/minute-positions")
def minute_positions(frame:int=Query(0,ge=0,le=89),line:str=Query("",max_length=32)):
    if type(frame) is not int or not 0<=frame<=89:raise HTTPException(400,"Invalid minute frame")
    segment=frame//18;f=minute_segment(segment)["frames"][frame%18]
    mode_map={"onibus":"bus","bus":"bus","brt":"brt","vlt":"tram","tram":"tram"}
    rows=[]
    for i,(lon,lat,code,mode) in enumerate(f["points"]):
        if line and code!=line:continue
        row={"id":"frame-"+str(i),"longitude":lon,"latitude":lat}
        if mode.lower() in mode_map:row["mode"]=mode_map[mode.lower()]
        rows.append(row)
    return {"kind":"historical_receipt_positions","historical_only":True,"source_run":MINUTE_SOURCE,"snapshot_sha256":MINUTE_ASSETS[segment].RAW_SHA256,"frame":frame,"frame_count":90,"resolution_minutes":1,"day":"2026-11-21","available_at":datetime.fromtimestamp(f["available_at_epoch"],timezone.utc).isoformat(),"line":line,"total":len(rows),"points":rows}

@router.get("/recent-positions")
def recent_positions():
    from .prototype_recent import recent_cache
    return recent_cache.read()
