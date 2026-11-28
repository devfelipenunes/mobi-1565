from datetime import date
from fastapi import APIRouter, HTTPException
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
