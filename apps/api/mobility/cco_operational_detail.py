"""Read-only, integrity-checked per-line metrics and short-interval components."""
import base64,gzip,hashlib,io,json,math
from collections import Counter
from functools import lru_cache
from copy import deepcopy
from fastapi import APIRouter, HTTPException, Query
from .cco_operational_asset import SOURCE_RUN, RAW_SHA256, RAW_BYTES, PACKED
from .capability_evidence import capability_evidence
router=APIRouter(prefix="/v1/operations/detail")
DAYS=("2026-11-07","2026-11-14","2026-11-21")

@lru_cache(maxsize=1)
def asset():
    if not 0<RAW_BYTES<=2*1024*1024 or len(PACKED)>600000:raise ValueError("detail size")
    with gzip.GzipFile(fileobj=io.BytesIO(base64.b64decode(PACKED,validate=True))) as z:raw=z.read(RAW_BYTES+1)
    if len(raw)!=RAW_BYTES or hashlib.sha256(raw).hexdigest()!=RAW_SHA256:raise ValueError("detail hash")
    d=json.loads(raw)
    if d["schema_version"]!=1 or d["kind"]!="historical_operational_detail" or d["historical_only"] is not True:raise ValueError("detail envelope")
    rows=d["line_metrics"];eps=d["short_episodes"]
    if len(rows)!=1917 or len(eps)!=2105 or len({(x["date"],x["line"],x["direction"]) for x in rows})!=len(rows) or len({x["id"] for x in eps})!=len(eps):raise ValueError("detail cardinality")
    for x in rows:
        if x["date"] not in DAYS or x["direction"] not in ("0","1") or not x["line"]:raise ValueError("scope")
        if not 0<=x["long"]<=x["eligible"] or not 0<=x["short"]<=x["eligible"] or not 0<=x["short_multistop"]<=x["short_components"]<=x["short"] or not 0<=x["ewt_intervals"]<=x["eligible"] or not 0<=x["supply_below_half"]<=x["supply_comparable"]<=x["supply_scheduled"] or x["supply_comparable"]+x["supply_insufficient"]!=x["supply_scheduled"]:raise ValueError("line denominators")
        if x["ewt_weighted_minutes"] is not None and not math.isfinite(x["ewt_weighted_minutes"]):raise ValueError("ewt")
    for x in eps:
        if x["date"] not in DAYS or x["direction"] not in ("0","1") or not 1<=x["stops"]<=x["observations"] or x["end_epoch"]<x["start_epoch"] or abs(x["span_s"]-(x["end_epoch"]-x["start_epoch"]))>1e-6:raise ValueError("episode")
    refs=capability_evidence()["days"]
    for day in refs:
        day_rows=[x for x in rows if x["date"]==day["date"]];day_eps=[x for x in eps if x["date"]==day["date"]]
        if sum(x["eligible"] for x in day_rows)!=day["nominal_reference"]["valid"] or sum(x["long"] for x in day_rows)!=day["episodes"]["long"]["raw_observations"] or sum(x["short"] for x in day_rows)!=day["episodes"]["short"]["raw_observations"] or sum(x["ewt_intervals"] for x in day_rows)!=day["ewt"]["intervals"] or len(day_eps)!=day["episodes"]["short"]["candidate_components"] or sum(x["observations"] for x in day_eps)!=day["episodes"]["short"]["raw_observations"]:raise ValueError("research mismatch")
    expected=Counter({(x["date"],x["line"],x["direction"]):x["short"] for x in rows if x["short"]})
    actual=Counter()
    for x in eps:actual[(x["date"],x["line"],x["direction"])]+=x["observations"]
    if expected!=actual:raise ValueError("member totals")
    return d

def result(kind,day,line,direction,offset,limit,rows):
    return {"kind":kind,"historical_only":True,"source_run":SOURCE_RUN,"snapshot_sha256":RAW_SHA256,"source_sha256":asset()["source_sha256"],"day":day,"line":line,"direction":direction,"total":len(rows),"offset":offset,"limit":limit,"has_more":offset+limit<len(rows),"items":deepcopy(rows[offset:offset+limit]),"limitations":asset()["limitations"]}

def filtered(collection,day,line,direction):
    if (day and day not in DAYS) or direction not in ("","0","1"):raise HTTPException(400,"Invalid scope")
    return [x for x in asset()[collection] if (not day or x["date"]==day) and (not line or x["line"]==line) and (not direction or x["direction"]==direction)]

@router.get("/lines")
def lines(line:str=Query(min_length=1,max_length=32),day:str="",direction:str=Query("",max_length=1),offset:int=Query(0,ge=0,le=2000),limit:int=Query(25,ge=1,le=50)):
    rows=filtered("line_metrics",day,line,direction)
    return result("cco_line_metrics",day,line,direction,offset,limit,rows)

@router.get("/short-episodes")
def short_episodes(day:str="",line:str=Query("",max_length=32),direction:str=Query("",max_length=1),offset:int=Query(0,ge=0,le=2105),limit:int=Query(25,ge=1,le=50)):
    rows=filtered("short_episodes",day,line,direction)
    return result("cco_short_components",day,line,direction,offset,limit,rows)
