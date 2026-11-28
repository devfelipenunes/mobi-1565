import os
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse
from datetime import datetime,timezone
from dataclasses import asdict
from .adapters.feeds import GBFSFeed
from .adapters.http import JsonClient
from .adapters.resilience import ResilientReader
from .network import bike_points
from .catalog import SOURCES
from .ports import FeedState
from .sample_guard import sample_slot
from .sample_cache import cache
import json
from .adapters.http import FeedUnavailable, InvalidPayload

router=APIRouter(prefix="/v1")
reader=ResilientReader(JsonClient(frozenset({"riodejaneiro.publicbikesystem.net"}),timeout_s=4),ttl_s=0,attempts=1,min_interval_s=1)

@router.get("/sources")
def sources():
    return {"sources":[asdict(s) for s in SOURCES],"semantics":"catalog, not a live health check"}

@router.get("/bicycles/sample")
def bicycles(limit:int=Query(10,ge=1,le=50)):
    if os.getenv("MOBILITY_LIVE_SAMPLE_ENABLED")!="1":
        raise HTTPException(503,"live sample not enabled")
    key=("gbfs",limit)
    enabled=os.getenv("MOBILITY_LIVE_CACHE_ENABLED")=="1"
    result=cache.get(key) if enabled else None
    if result is not None:return JSONResponse(result,headers={"Cache-Control":"no-store"})
    with sample_slot("gbfs"):
        result=cache.get(key) if enabled else None
        if result is not None:return JSONResponse(result,headers={"Cache-Control":"no-store"})
        response=_bicycles(limit)
        if enabled and response.status_code==200:cache.put(key,json.loads(response.body))
        return response

def _bicycles(limit):
    try:
        points=bike_points(reader)
        r=GBFSFeed(reader,lambda:datetime.now(timezone.utc)).read()
        if r.state not in (FeedState.DATA,FeedState.EMPTY):
            return JSONResponse({"state":r.state.value,"features":[]},status_code=502)
        status={}
        for row in r.records:
            if row.station in status: raise ValueError("duplicate station status")
            status[row.station]=row
        features=[]
        for p in sorted(points,key=lambda p:p.ref.identifier)[:limit]:
            s=status.get(p.ref)
            features.append({"type":"Feature","geometry":p.point.geojson(),"properties":{"station_id":p.ref.identifier,"mode":"bicycle","name":p.name,"bikes":s.bikes if s else None,"docks":s.docks if s else None,"observed_at":s.provenance.observed_at.isoformat() if s and s.provenance.observed_at else None,"received_at":s.provenance.received_at.isoformat() if s else None}})
        return JSONResponse({"type":"FeatureCollection","state":"data" if features else "empty","features":features,"sample":True,"has_more":len(points)>limit},headers={"Cache-Control":"no-store"})
    except (InvalidPayload,ValueError,KeyError,TypeError,OSError):
        return JSONResponse({"state":"invalid","features":[]},status_code=502)
    except FeedUnavailable:
        return JSONResponse({"state":"unavailable","features":[]},status_code=502)
