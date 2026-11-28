"""Bounded historical indicators. Counts never imply confirmed events or demand."""
from collections import Counter, defaultdict
from copy import deepcopy
from functools import lru_cache
from math import cos, radians, floor
from fastapi import APIRouter, HTTPException, Query
from .capability_evidence import capability_evidence
from .source_evidence import source_evidence
from .investigation import _catalog
from .investigation_snapshot import RAW_SHA256, SOURCE_RUN
from .cco_geometry import geometry
from .closure_evidence import OFFICIAL

router=APIRouter(prefix="/v1/operations/analytics")
DAYS=("2026-11-07","2026-11-14","2026-11-21")
def meta(kind):
    return {"kind":kind,"historical_only":True,"snapshot_sha256":RAW_SHA256,"source_run":SOURCE_RUN,"days":list(DAYS)}

@router.get("/overview")
def overview(day:str=""):
    if day and day not in DAYS:raise HTTPException(400,"Invalid day")
    d=capability_evidence()
    rows=[]
    for x in d["days"]:
        if day and x["date"]!=day:continue
        c=x["supply"]["counts"];e=x["episodes"];n=x["nominal_reference"]
        rows.append({"date":x["date"],"intervals":x["intervals"],"nominal":n["valid"],"no_key":n["no_key"],"outside_band":n["outside_band"],"ambiguous":n["ambiguous"],"long":e["long"]["raw_observations"],"long_components":e["long"]["candidate_components"],"dual":e["dual"]["raw_observations"] if x["dual_reference"] else None,"dual_components":e["dual"]["candidate_components"] if x["dual_reference"] else None,"short":e["short"]["raw_observations"],"short_components":e["short"]["candidate_components"],"short_multistop":e["short"]["multi_stop_components"],"supply_scheduled":c["scheduled_groups"],"supply_comparable":c["comparable_groups"],"supply_insufficient":c["insufficient_observed_group"],"supply_ambiguous":c["ambiguous_groups"],"supply_below_half":c["ratio_under_half"],"ewt_p95_minutes":x["ewt"]["p95_minutes"],"ewt_weighted_minutes":x["ewt"]["time_weighted_minutes"],"ewt_intervals":x["ewt"]["intervals"],"replay_reference":x["replay"]["reference"],"replay_matched":x["replay"]["matched"],"replay_p95_s":x["replay"]["availability_p95_s"]})
    return {**meta("cco_analytics_overview"),"day":day,"rows":rows,"research_source":d["source_runs"][0],"scope":"citywide_selected_days_not_line","recurrence":d["recurrence"] if not day else None,"capabilities":d["capabilities"],"limitations":["Short candidates are not confirmed bunching.","Supply groups are stop/shape exposure, not trips or active fleet.","EWT is conditional on eligible strata, not passenger-weighted.","Nominal coverage is not GPS coverage."]}

@lru_cache(maxsize=1)
def recurrence_rows():
    d,_,_=_catalog();groups=defaultdict(list)
    for row in d["rankings"]:groups[(row["line"],row["direction_id"])].append(row)
    rows=[]
    for (line,direction),rs in groups.items():
        rs=sorted(rs,key=lambda x:x["date"]);eligible=sum(x["eligible_intervals"] for x in rs);long=sum(x["nominal_long"] for x in rs)
        rows.append({"line":line,"direction":direction,"comparable_days":len(rs),"positive_days":sum(x["nominal_long"]>0 for x in rs),"eligible":eligible,"long":long,"rate":round(long/eligible,6),"daily":[{"date":x["date"],"eligible":x["eligible_intervals"],"long":x["nominal_long"],"dual":x["dual_long"] if x["date"]!=DAYS[0] else None} for x in rs]})
    return sorted(rows,key=lambda x:(-x["positive_days"],-x["comparable_days"],-x["rate"],-x["eligible"],x["line"],x["direction"]))

@router.get("/recurrence")
def recurrence(line:str=Query("",max_length=32),direction:str=Query("",max_length=1),offset:int=Query(0,ge=0,le=1000),limit:int=Query(25,ge=1,le=50)):
    if direction not in ("","0","1"):raise HTTPException(400,"Invalid direction")
    rows=[r for r in recurrence_rows() if (not line or r["line"]==line) and (not direction or r["direction"]==direction)]
    return {**meta("cco_line_recurrence"),"line":line,"direction":direction,"total":len(rows),"offset":offset,"limit":limit,"has_more":offset+limit<len(rows),"items":deepcopy(rows[offset:offset+limit]),"scope":"ranking_groups_min20_per_day","limitation":"Missing day is not zero; recurrence only in observed windows, not prediction."}

@router.get("/hotspots")
def hotspots(day:str="",line:str=Query("",max_length=32),direction:str=Query("",max_length=1),offset:int=Query(0,ge=0,le=2000),limit:int=Query(25,ge=1,le=50)):
    if (day and day not in DAYS) or direction not in ("","0","1"):raise HTTPException(400,"Invalid scope")
    d,_,_=_catalog();coords=geometry()["coordinates"];groups=defaultdict(list)
    # Approximate local 1km cells, not official corridors or neighborhoods.
    sx=111320*cos(radians(-22.92));sy=110540
    for x in d["items"]:
        if (day and x["date"]!=day) or (line and x["line"]!=line) or (direction and x["direction_id"]!=direction):continue
        lon,lat=coords[x["stop_id"]];key=(floor((lon+43.25)*sx/1000),floor((lat+22.92)*sy/1000))
        groups[key].append(x)
    rows=[]
    for (ix,iy),xs in groups.items():
        stops={x["stop_id"] for x in xs};lines=Counter(x["line"] for x in xs)
        rows.append({"id":f"{ix}:{iy}","longitude":-43.25+(ix+.5)*1000/sx,"latitude":-22.92+(iy+.5)*1000/sy,"observation_count":len(xs),"distinct_stops":len(stops),"distinct_lines":len(lines),"positive_days":len({x["date"] for x in xs}),"dual":sum(x["dual_reference"] for x in xs),"lines":[{"line":k,"count":n} for k,n in sorted(lines.items(),key=lambda t:(-t[1],t[0]))[:5]]})
    rows.sort(key=lambda x:(-x["observation_count"],x["id"]))
    return {**meta("cco_candidate_hotspots"),"day":day,"line":line,"direction":direction,"total":len(rows),"observations":sum(x["observation_count"] for x in rows),"offset":offset,"limit":limit,"has_more":offset+limit<len(rows),"items":rows[offset:offset+limit],"scope":"candidate_count_only_approximate_1km_grid","limitation":"No eligible-interval denominator; not a risk or corridor rate. Cell center is not a stop or incident."}

@router.get("/quality")
def quality():
    d=source_evidence();t=d["telemetry"];o=d["official"]
    return {**meta("cco_source_quality"),"telemetry":t,"official":o,"scope":"provider_first_page_sample_not_representative","limitations":["Field presence is not fleet coverage.","Official RIO August and GPS November are not comparable.","Live feed availability is not checked by this endpoint."]}

@router.get("/operator-links")
def operator_links(line:str=Query(min_length=1,max_length=32)):
    rows=[x for x in OFFICIAL if x["service"]==line]
    return {**meta("cco_operator_reference"),"line":line,"system":"RIO","period":["2026-08-24","2026-08-31"],"consortia":sorted({x["consortium"] for x in rows}),"planned":sum(x["planned"] for x in rows) if rows else None,"performed":sum(x["performed"] for x in rows) if rows else None,"records":sum(x["records"] for x in rows) if rows else None,"reconciliation":"not_comparable","source":source_evidence()["official"]["source"],"limitation":"Exact service-code match in official August RIO sample only; not ownership of November GPS records."}
