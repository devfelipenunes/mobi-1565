import os
from typing import Literal
from fastapi import APIRouter, Query, HTTPException
from fastapi.responses import JSONResponse
from .query import vehicle_sample
from .sample_guard import sample_slot
from .sample_cache import cache

router=APIRouter(prefix="/v1")
@router.get("/vehicles/sample")
def vehicles(mode:Literal["bus","brt","tram"]="bus",limit:int=Query(5,ge=1,le=20)):
    if os.getenv("MOBILITY_LIVE_SAMPLE_ENABLED")!="1":
        raise HTTPException(503,"live sample not enabled")
    key=('its',mode,limit)
    enabled=os.getenv('MOBILITY_LIVE_CACHE_ENABLED')=='1'
    result=cache.get(key) if enabled else None
    if result is None:
        with sample_slot('its'):
            result=cache.get(key) if enabled else None
            if result is None:
                result=vehicle_sample(mode,limit)
                if enabled:cache.put(key,result)
    code=200 if result["state"] in ("data","empty") else 502
    return JSONResponse(result,status_code=code,headers={"Cache-Control":"no-store"})
