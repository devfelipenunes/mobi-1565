"""Historical, bounded evidence summaries and deterministic review guidance."""
from collections import Counter,defaultdict
from fastapi import APIRouter,Query,HTTPException
from .investigation import _catalog,detail
from .investigation_snapshot import RAW_SHA256,SOURCE_RUN
from .line_catalog import CATALOG
from .closure_evidence import OFFICIAL
router=APIRouter(prefix="/v1/operations")
DAYS=("2026-11-07","2026-11-14","2026-11-21")
@router.get("/line-profile")
def line_profile(line:str=Query(min_length=1,max_length=32)):
    d,_,_=_catalog()
    routes=[{"id":x[0],"line":x[1],"description":x[2],"route_type":x[3]} for x in CATALOG["rows"] if x[1]==line]
    rows=[x for x in d["items"] if x["line"]==line]
    ranks=[x for x in d["rankings"] if x["line"]==line]
    groups=[]
    for day in DAYS:
        for direction in ("0","1"):
            selected=[x for x in rows if x["date"]==day and str(x["direction_id"])==direction]
            rank=next((r for r in ranks if r["date"]==day and str(r["direction_id"])==direction),None)
            groups.append({"date":day,"direction":direction,"candidates":len(selected),"dual":sum(x["dual_reference"] for x in selected),"stops":len({x["stop_id"] for x in selected}),"eligible_intervals":rank["eligible_intervals"] if rank else None,"nominal_long_rate":rank["nominal_long_rate"] if rank else None})
    return {"kind":"historical_line_profile","historical_only":True,"line":line,"routes":routes,"groups":groups,"source_run":SOURCE_RUN,"snapshot_sha256":RAW_SHA256,"limitation":"GTFS code match only. Ranking denominator only for eligible groups with >=20 intervals. Zero candidates does not prove regularity."}
@router.get("/operator-summary")
def operator_summary():
    groups=defaultdict(lambda:{"planned":0,"performed":0,"records":0,"services":set()})
    for r in OFFICIAL:
        g=groups[r["consortium"]]
        for k in ("planned","performed","records"):g[k]+=r[k]
        g["services"].add(r["service"])
    return {"kind":"official_operator_summary","historical_only":True,"start":"2026-08-24","end":"2026-08-31","reconciliation":"not_comparable","items":[{"consortium":k,**g,"services":len(g["services"])} for k,g in sorted(groups.items())],"source":"https://docs.google.com/spreadsheets/d/15YGAXCdHeDH2kANS_vo1jvK9oJPG2oupLl6nTZWMBco/edit"}
@router.get("/review-guidance")
def review_guidance(id:str=Query(min_length=24,max_length=24,pattern="^[a-f0-9]{24}$")):
    d=detail("items",id)
    if d is None:raise HTTPException(404,"Candidate not found")
    r=d["item"];support=r["support"]
    checks=["Conferir cobertura de GPS e a sequência de paradas.","Conferir o sentido e a programação da linha no período.","Confrontar com uma fonte independente antes de concluir irregularidade."]
    if support!="dual_supported":checks.insert(0,"Não inferir confirmação histórica: referência anterior ausente, limitada ou discordante.")
    return {"kind":"deterministic_review_guidance","historical_only":True,"id":id,"snapshot_sha256":RAW_SHA256,"source_run":SOURCE_RUN,"support":support,"interval_s":r["interval_s"],"nominal_s":r["nominal_s"],"prior_median_s":r["prior_median_s"],"prior_intervals":r["prior_intervals"],"checks":checks,"conclusion":"human_review_required","limitations":["No independent field confirmation","No automatic notice or sanction","Not a calibrated probability or LLM"]}
