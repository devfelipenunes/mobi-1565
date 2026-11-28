"""Explicit local ingestion of aggregate sample snapshots; no scheduler."""
import json
from datetime import datetime
from .domain import utc
from .storage import Snapshot
from .catalog import source_by_id

def collect(source_id:str,feed,clock):
    source_by_id(source_id)
    result=feed.read()
    captured=utc(clock())
    # Aggregate only; never persist public vehicle IDs or passenger data.
    observed=[r.provenance.observed_at for r in result.records if r.provenance.observed_at is not None]
    payload={"count":len(result.records),"has_more":bool(result.next_cursor),"observed_min":min(observed).isoformat() if observed else None,"observed_max":max(observed).isoformat() if observed else None}
    return Snapshot(source_id,captured,result.state.value,json.dumps(payload,separators=(",",":")))

def ingest(store,source_id,feed,clock):
    row=collect(source_id,feed,clock)
    store.append([row])
    return row

def eligible_for_refresh(last_capture:datetime|None,now:datetime,min_interval_s:int):
    if type(min_interval_s) is not int or min_interval_s<1:raise ValueError("positive interval required")
    now=utc(now)
    if last_capture is None:return True
    return (now-utc(last_capture)).total_seconds()>=min_interval_s
