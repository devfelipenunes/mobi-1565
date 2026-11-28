from datetime import date
from fastapi import APIRouter, HTTPException, Query
from .operational_evidence import evidence
router=APIRouter(prefix="/v1/operations")

@router.get("/evidence")
def historical_evidence(day:date|None=None):
    result=evidence(day)
    if not result["days"]:
        raise HTTPException(404,"No evidence for requested date")
    return result

from .event_catalog import event_page,event_detail
@router.get("/events")
def events(offset:int=Query(0,ge=0,le=10000),limit:int=Query(20,ge=1,le=50)):
    return event_page(offset,limit)
@router.get("/events/{event_id}")
def event(event_id:str):
    if len(event_id)!=20 or any(c not in "0123456789abcdef" for c in event_id):raise HTTPException(404,"Candidate not found")
    x=event_detail(event_id)
    if x is None:raise HTTPException(404,"Candidate not found")
    return x
