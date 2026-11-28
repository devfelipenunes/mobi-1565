from datetime import date
from fastapi import APIRouter, HTTPException, Query
from typing import Literal
from .operational_evidence import evidence
router=APIRouter(prefix="/v1/operations")

@router.get("/evidence")
def historical_evidence(day:date|None=None):
    result=evidence(day)
    if not result["days"]:
        raise HTTPException(404,"No evidence for requested date")
    return result

from .capability_evidence import capability_evidence
@router.get("/capabilities")
def historical_capabilities():
    return capability_evidence()

from .investigation import overview, page, detail

INVESTIGATION_DAYS = frozenset(date.fromisoformat(value) for value in ("2026-11-07", "2026-11-14", "2026-11-21"))

def investigation_day(day: date | None) -> str | None:
    if day is not None and day not in INVESTIGATION_DAYS:
        raise HTTPException(400, "Date outside historical investigation coverage")
    return day.isoformat() if day is not None else None

@router.get("/investigations")
def investigation_overview():
    return overview()

@router.get("/investigations/candidates")
def investigation_candidates(offset:int=Query(0,ge=0,le=100000),limit:int=Query(25,ge=1,le=100),day:date|None=None,line:str|None=Query(None,min_length=1,max_length=32),direction:Literal["0","1"]|None=None,dual_only:bool=False,order:Literal["review"]|None=None,stop_id:str|None=Query(None,min_length=1,max_length=128)):
    return page("items",offset,limit,investigation_day(day),line,direction,dual_only=dual_only,order=order,stop_id=stop_id)

@router.get("/investigations/candidates/{identifier}")
def investigation_candidate(identifier:str):
    result=detail("items",identifier)
    if result is None:raise HTTPException(404,"Candidate not found")
    return result

@router.get("/investigations/episodes")
def investigation_episodes(offset:int=Query(0,ge=0,le=100000),limit:int=Query(25,ge=1,le=100),day:date|None=None,line:str|None=Query(None,min_length=1,max_length=32),direction:Literal["0","1"]|None=None,kind:Literal["nominal_long","dual_long"]|None=None):
    return page("episodes",offset,limit,investigation_day(day),line,direction,kind=kind)

@router.get("/investigations/episodes/{identifier}")
def investigation_episode(identifier:str):
    result=detail("episodes",identifier)
    if result is None:raise HTTPException(404,"Episode not found")
    return result

@router.get("/investigations/episodes/{identifier}/observations")
def investigation_episode_observations(identifier:str,offset:int=Query(0,ge=0,le=100000),limit:int=Query(25,ge=1,le=100)):
    result=page("items",offset,limit,episode_id=identifier)
    if result is None:raise HTTPException(404,"Episode not found")
    return result

@router.get("/investigations/rankings")
def investigation_rankings(offset:int=Query(0,ge=0,le=100000),limit:int=Query(25,ge=1,le=100),day:date|None=None,line:str|None=Query(None,min_length=1,max_length=32),direction:Literal["0","1"]|None=None):
    return page("rankings",offset,limit,investigation_day(day),line,direction)

from .source_evidence import source_evidence
@router.get("/source-evidence")
def historical_source_evidence():
    return source_evidence()

from .closure_evidence import official_page,territorial_summary
@router.get("/official-departures")
def official_departures(offset:int=Query(0,ge=0,le=100000),limit:int=Query(25,ge=1,le=100),day:date|None=None,line:str|None=Query(None,min_length=1,max_length=32),direction:str|None=Query(None,min_length=1,max_length=8)):
    return official_page(offset,limit,day.isoformat() if day else None,line,direction)
@router.get("/territorial-summary")
def historical_territorial_summary():
    return territorial_summary()
