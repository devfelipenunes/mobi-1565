"""Read-only pilot endpoint; a shared persistent volume is required."""
from contextlib import closing
import os
import sqlite3
from datetime import datetime,timezone,timedelta
from pathlib import Path
from fastapi import APIRouter,HTTPException,Query,Header
from .operational_remote import authorize,remote_read
from typing import Literal
from .operational_recovery import minute_summary
from .operational_ingest import minute_of
from .operational_ingest import status,source_name

router=APIRouter(prefix="/v1/sources")

def store_query(query):
    path=os.environ.get("MOBILITY_OPERATIONAL_DB")
    if not path:
        raise HTTPException(503,"operational store not configured")
    try:
        uri=Path(path).resolve().as_uri()+"?mode=ro"
        with closing(sqlite3.connect(uri,uri=True,timeout=2)) as db:
            result=query(db)
            return {**result,"source":source_name(db)} if result is not None else None
    except (OSError,sqlite3.Error,ValueError):
        raise HTTPException(503,"operational store unavailable")

@router.get("/freshness")
def freshness(authorization:str|None=Header(None)):
    authorize(authorization)
    remote=remote_read("freshness",{},"operational_source_status")
    if remote is not None:return remote
    return store_query(lambda db:status(db,datetime.now(timezone.utc)))

@router.get("/collection-summary")
def collection_summary(mode:Literal["bus","brt","tram"]="bus",minutes:int=Query(30,ge=1,le=120),authorization:str|None=Header(None)):
    authorize(authorization)
    remote=remote_read("collection-summary",{"mode":mode,"minutes":minutes},"receipt_causal_collection_summary")
    if remote is not None:return remote
    cutoff=datetime.now(timezone.utc)
    end=minute_of(cutoff)
    return store_query(lambda db:minute_summary(db,mode,end-timedelta(minutes=minutes),end,cutoff))

@router.get("/pilot-metrics")
def pilot_metrics(mode:Literal["bus","brt","tram"]="bus",authorization:str|None=Header(None)):
    authorize(authorization)
    remote=remote_read("pilot-metrics",{"mode":mode},"operational_pilot_metrics")
    if remote is not None:return remote
    from .operational_metrics import latest
    result=store_query(lambda db:latest(db,mode))
    if result is None:raise HTTPException(503,"pilot metrics not materialized")
    return result

@router.get("/recent-positions")
def recent_positions(line:str=Query("",max_length=32),direction:Literal["","0","1"]="",authorization:str|None=Header(None)):
    authorize(authorization)
    remote=remote_read("recent-positions",{"line":line,"direction":direction},"gtfs_recent_positions")
    if remote is not None:
        if remote.get("source")!="gtfs.bus" or remote.get("line")!=line or remote.get("direction")!=direction or remote.get("identity_crosswalk_verified") is not False:raise HTTPException(503,"pilot bridge scope mismatch")
        return remote
    from .recent_positions import project
    return store_query(lambda db:project(db,datetime.now(timezone.utc),line,direction))
