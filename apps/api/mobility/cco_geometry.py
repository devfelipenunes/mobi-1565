"""Exact stop coordinates from the hash-verified challenge GTFS; retrospective only."""
import base64,gzip,hashlib,io,json,math,re
from functools import lru_cache
from .cco_geometry_snapshot import RAW_BYTES,RAW_SHA256,CATALOG_SHA256,GTFS_SHA256,PACKED
from .investigation_snapshot import RAW_SHA256 as CURRENT_CATALOG
from .investigation import detail, candidate_stop_counts
from fastapi import APIRouter,HTTPException,Query
router=APIRouter(prefix="/v1/operations/investigations")
@lru_cache(maxsize=1)
def geometry():
    if not 0<RAW_BYTES<=512*1024 or len(PACKED)>200000 or CURRENT_CATALOG!=CATALOG_SHA256:raise ValueError("geometry snapshot mismatch")
    with gzip.GzipFile(fileobj=io.BytesIO(base64.b64decode(PACKED,validate=True))) as f:raw=f.read(RAW_BYTES+1)
    if len(raw)!=RAW_BYTES or hashlib.sha256(raw).hexdigest()!=RAW_SHA256:raise ValueError("geometry integrity")
    d=json.loads(raw)
    if d["schema_version"]!=1 or d["historical_only"] is not True or d["catalog_sha256"]!=CATALOG_SHA256 or d["gtfs_sha256"]!=GTFS_SHA256 or d["mapped_observations"]!=4274 or d["mapped_stops"]!=len(d["coordinates"]):raise ValueError("geometry metadata")
    for p in d["coordinates"].values():
        if len(p)!=2 or not all(isinstance(x,(int,float)) and math.isfinite(x) for x in p) or not(-180<=p[0]<=180 and -90<=p[1]<=90):raise ValueError("geometry coordinate")
    return d
@router.get("/geometry")
def candidate_geometry(ids:str=Query(min_length=24,max_length=624),snapshot:str=Query(min_length=64,max_length=64)):
    keys=ids.split(",")
    if not 1<=len(keys)<=25 or len(set(keys))!=len(keys) or any(not re.fullmatch(r"[a-f0-9]{24}",i) for i in keys):raise HTTPException(400,"Invalid candidate IDs")
    if snapshot!=CATALOG_SHA256:raise HTTPException(409,"Snapshot mismatch")
    d=geometry();points=[]
    for i in keys:
        result=detail("items",i)
        if result is None:raise HTTPException(404,"Candidate not found")
        k=result["item"]["stop_id"];p=d["coordinates"].get(k)
        if p is None:raise HTTPException(503,"Stop geometry missing")
        points.append({"id":i,"stop_id":k,"longitude":p[0],"latitude":p[1]})
    return {"historical_only":True,"kind":"gtfs_stop_geometry","catalog_sha256":CATALOG_SHA256,"gtfs_sha256":GTFS_SHA256,"geometry_sha256":RAW_SHA256,"points":points}

@router.get("/geometry-summary")
def geometry_summary(snapshot:str=Query(min_length=64,max_length=64),day:str="",line:str=Query("",max_length=32),dual_only:bool=False,direction:str=""):
    if snapshot!=CATALOG_SHA256:raise HTTPException(409,"Snapshot mismatch")
    if day not in ("","2026-11-07","2026-11-14","2026-11-21"):raise HTTPException(400,"Invalid day")
    if direction not in ("","0","1"):raise HTTPException(400,"Invalid direction")
    d=geometry();counts,total=candidate_stop_counts(day or None,line or None,dual_only,direction or None)
    points=[]
    for k,n in sorted(counts.items()):
        p=d["coordinates"].get(k)
        if p is None:raise HTTPException(503,"Stop geometry missing")
        points.append({"id":k,"longitude":p[0],"latitude":p[1],"observation_count":n})
    return {"historical_only":True,"kind":"gtfs_stop_summary","catalog_sha256":CATALOG_SHA256,"gtfs_sha256":GTFS_SHA256,"geometry_sha256":RAW_SHA256,"day":day,"line":line,"direction":direction,"dual_only":dual_only,"total":total,"points":points}
