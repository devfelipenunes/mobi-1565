"""Bounded static GTFS queries from an explicitly configured local snapshot."""
import os
from functools import lru_cache
from zipfile import BadZipFile
from pathlib import Path
from itertools import islice
from fastapi import APIRouter, HTTPException, Query
from .adapters.gtfs import Schedule
from .network import gtfs_lines, route_shapes
from .line_catalog import catalog_page

router=APIRouter(prefix="/v1/network")
def _signature(stat):
    return (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)

@lru_cache(maxsize=1)
def _schedule_version(path, signature):
    with Path(path).open("rb") as f:
        if _signature(os.fstat(f.fileno())) != signature:
            raise ValueError("GTFS changed before read")
        body = f.read(32*1024*1024+1)
        if _signature(os.fstat(f.fileno())) != signature:
            raise ValueError("GTFS changed during read")
    return Schedule(body, "gtfs:rio")

def schedule():
    path=os.getenv("MOBILITY_GTFS_PATH")
    if not path: raise HTTPException(503,"GTFS snapshot not configured")
    try:
        resolved = Path(path).resolve(strict=True)
        return _schedule_version(str(resolved), _signature(resolved.stat()))
    except (OSError,ValueError,BadZipFile): raise HTTPException(503,"GTFS snapshot unavailable")

def page(rows,offset,limit):
    selected=list(islice(rows,offset,offset+limit+1))
    return selected[:limit],len(selected)>limit

@router.get("/stops")
def stops(offset:int=Query(0,ge=0,le=100000),limit:int=Query(50,ge=1,le=200)):
    try: rows,more=page(schedule().stops(),offset,limit)
    except (ValueError,KeyError,BadZipFile): raise HTTPException(503,"invalid GTFS stop data")
    return {"items":[{"id":r.ref.identifier,"namespace":r.ref.namespace,"name":r.name,"point":r.point.geojson() if r.point else None} for r in rows],"has_more":more,"offset":offset,"static":True}

@router.get("/lines")
def lines(offset:int=Query(0,ge=0,le=100000),limit:int=Query(50,ge=1,le=200),q:str=Query("",max_length=64)):
    if not os.getenv("MOBILITY_GTFS_PATH"): return catalog_page(offset,limit,q)
    if q:raise HTTPException(422,"Search requires versioned catalog")
    try: rows,more=page(gtfs_lines(schedule()),offset,limit)
    except (ValueError,KeyError,BadZipFile): raise HTTPException(503,"invalid GTFS line data")
    return {"items":[{"id":r.ref.identifier,"namespace":r.ref.namespace,"short_name":r.short_name,"long_name":r.long_name,"route_type":r.route_type} for r in rows],"has_more":more,"offset":offset,"static":True}

@router.get("/shapes")
def shapes(route_id:str=Query(min_length=1,max_length=128)):
    try:
        rows=route_shapes(schedule(),route_id,max_points=10000)
    except (ValueError,KeyError,BadZipFile): raise HTTPException(422,"invalid or oversized shape result")
    features=[{"type":"Feature","geometry":{"type":"LineString","coordinates":[[p.longitude,p.latitude] for p in points]},"properties":{"shape_id":sid,"route_id":route_id}} for sid,points in rows.items() if len(points)>=2]
    return {"type":"FeatureCollection","features":features,"static":True}
