import os
from typing import Literal
from fastapi import APIRouter, Query, HTTPException
from fastapi.responses import JSONResponse
from .query import vehicle_sample
from .sample_guard import sample_slot

router=APIRouter(prefix="/v1")
@router.get("/vehicles/sample")
def vehicles(mode:Literal["bus","brt","tram"]="bus",limit:int=Query(5,ge=1,le=20)):
    if os.getenv("MOBILITY_LIVE_SAMPLE_ENABLED")!="1":
        raise HTTPException(503,"live sample not enabled")
    with sample_slot('its'):
        result=vehicle_sample(mode,limit)
    code=200 if result["state"] in ("data","empty") else 502
    return JSONResponse(result,status_code=code,headers={"Cache-Control":"no-store"})
