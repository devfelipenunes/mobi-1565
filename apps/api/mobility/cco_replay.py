"""Read-only receipt-causal historical aggregates, not live vehicle positions."""
import hashlib,json
from datetime import datetime,timedelta
from functools import lru_cache
from copy import deepcopy
from fastapi import APIRouter
from .cco_replay_snapshot import RAW,RAW_SHA256
router=APIRouter(prefix="/v1/operations")
@lru_cache(maxsize=1)
def _replay():
    if len(RAW)>32768 or hashlib.sha256(RAW.encode()).hexdigest()!=RAW_SHA256:raise ValueError("replay integrity")
    d=json.loads(RAW)
    if d["schema_version"]!=1 or d["historical_only"] is not True or d["day"]!="2026-11-21" or d["kind"]!="receipt_causal_aggregate_replay" or d["prefix_checks"]!=[15,30,60] or len(d["frames"])!=90:raise ValueError("replay envelope")
    cum=0;previous=None
    for i,r in enumerate(d["frames"]):
        stamp=datetime.fromisoformat(r["available_at"])
        if r["bucket"]!=i or stamp.tzinfo is None or (previous is not None and stamp-previous!=timedelta(minutes=1)):raise ValueError("replay time")
        if any(type(r[k]) is not int or r[k]<0 for k in ("received_records","estimated_passages_available","cumulative_estimated_passages")):raise ValueError("replay count")
        cum+=r["estimated_passages_available"]
        if cum!=r["cumulative_estimated_passages"]:raise ValueError("replay total")
        previous=stamp
    return {**d,"snapshot_sha256":RAW_SHA256,"source_run":"https://github.com/devfelipenunes/mobi-1565/actions/runs/46167330584"}
@router.get("/replay")
def replay():
    return deepcopy(_replay())
