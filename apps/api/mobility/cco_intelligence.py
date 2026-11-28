"""Historical, bounded evidence summaries and deterministic review guidance."""
from collections import Counter,defaultdict
from functools import lru_cache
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

from datetime import datetime
from math import cos, radians, hypot
from .cco_geometry import geometry

def _time(s):
    return datetime.fromisoformat(s.replace("Z","+00:00")).timestamp()

def _distance(a,b):
    return hypot((a[0]-b[0])*111320*cos(radians((a[1]+b[1])/2)),(a[1]-b[1])*110540)

@lru_cache(maxsize=1)
def _short_context_index():
    from .cco_drilldown import data
    _, episodes, members = data()
    index = defaultdict(list)
    for sid, short in episodes.items():
        key = (short["date"], short["line"], str(short["direction"]))
        index[key].append((sid, short, members[sid]))
    return index

@lru_cache(maxsize=1)
def _long_day_index():
    d, _, _ = _catalog()
    index = defaultdict(list)
    for x in d["items"]:
        index[x["date"]].append((x, _time(x["start_utc"]), _time(x["end_utc"])))
    return index

def related_short_evidence(e, members):
    # Same date, line, direction, shape, stop and sequence; proximity is not cause.
    from .cco_drilldown import SOURCE_RUN as short_source, RAW_SHA256 as short_sha
    context = (e["date"], e["line"], str(e["direction_id"]))
    keys=defaultdict(list)
    for m in members:
        keys[(m["shape_id"],m["stop_id"],str(m["stop_sequence"]))].append((_time(m["start_utc"]),_time(m["end_utc"]),m["id"]))
    matched=[];matched_long=set();stops=set()
    for sid,short,short_members in _short_context_index().get(context, ()):
        for m in short_members:
            candidates=keys.get((short["shape_id"],m["stop_id"],str(m["stop_sequence"])),[])
            near=[(max(0,a-m["end_epoch"],m["start_epoch"]-b),mid) for a,b,mid in candidates]
            near=[(gap,mid) for gap,mid in near if gap<=300]
            if not near:continue
            matched_long.update(mid for _,mid in near);stops.add(m["stop_id"])
            matched.append({"id":m["id"],"short_episode_id":sid,"stop_id":m["stop_id"],"gap_s":min(gap for gap,_ in near)})
    matched.sort(key=lambda m:(m["gap_s"],m["id"]))
    return {"source_run":short_source,"snapshot_sha256":short_sha,"matched_short_observations":len(matched),"matched_long_observations":len(matched_long),"distinct_stops":len(stops),"short_components":len({m["short_episode_id"] for m in matched}),"items":matched[:25],"scope":"same_day_line_direction_shape_stop_sequence_within_300_seconds","limitations":"Temporal proximity only; no confirmed bunching, vehicle identity, fleet or cause."}

@router.get("/episode-guidance")
def episode_guidance(id:str=Query(min_length=24,max_length=24,pattern="^[a-f0-9]{24}$")):
    d,items,episodes=_catalog()
    e=episodes.get(id)
    if e is None:raise HTTPException(404,"Episode not found")
    members=[items[k] for k in e["member_ids"]];coords=geometry()["coordinates"]
    own=[(coords[x["stop_id"]],_time(x["start_utc"]),_time(x["end_utc"])) for x in members]
    nearby=set()
    for x,a,b in _long_day_index().get(e["date"], ()):
        if x["line"]==e["line"] or x["stop_id"] not in coords or x["line"] in nearby:continue
        if any(max(0,a-end,start-b)<=1200 and _distance(point,coords[x["stop_id"]])<=1500 for point,start,end in own):nearby.add(x["line"])
    dates=sorted({x["date"] for x in d["items"] if x["line"]==e["line"] and x["direction_id"]==e["direction_id"]})
    short=related_short_evidence(e,members)
    hypotheses=[{"code":"shared_corridor","level":"investigate" if len(nearby)>=2 else "insufficient","evidence":f"{len(nearby)} outras linhas com candidatos até 1,5 km e 20 min dos intervalos do episódio.","action":"Conferir ocorrências viárias em fonte independente; proximidade não demonstra causa comum."},{"code":"recurrence","level":"investigate" if len(dates)==3 else "insufficient","evidence":f"Candidatos na linha e sentido em {len(dates)}/3 dias observados.","action":"Revisar programação e cobertura com a operadora; recorrência não prova causa."},{"code":"fleet_bunching_travel","level":"investigate" if short["distinct_stops"]>=2 else "insufficient" if short["matched_short_observations"] else "unavailable","evidence":f'{short["matched_short_observations"]} intervalos curtos associados por contexto e proximidade de até 5 min, em {short["distinct_stops"]} paradas. Não comprova comboio; frota e tempo de ciclo seguem sem confirmação.',"action":"Conferir sequência de veículos e registros de despacho antes de concluir comboio ou sugerir intervenção."}]
    owners={"shared_corridor":("Equipe de operação viária","Registro independente de ocorrência no corredor e período"),"recurrence":("Equipe de programação e operadora","Programação vigente e cobertura do serviço"),"fleet_bunching_travel":("Despacho da operadora","Sequência identificável de veículos, quadro e tempo de ciclo")}
    recommendations=[{"hypothesis_code":h["code"],"state":"verify_before_intervention" if h["level"]=="investigate" else "collect_missing_evidence","responsible_role":owners[h["code"]][0],"missing_evidence":owners[h["code"]][1],"action":h["action"],"source_run":short["source_run"] if h["code"]=="fleet_bunching_travel" else SOURCE_RUN,"snapshot_sha256":short["snapshot_sha256"] if h["code"]=="fleet_bunching_travel" else RAW_SHA256,"human_review_required":True} for h in hypotheses]
    return {"kind":"episode_hypotheses","historical_only":True,"id":id,"snapshot_sha256":RAW_SHA256,"source_run":SOURCE_RUN,"date":e["date"],"line":e["line"],"direction":e["direction_id"],"observations":len(members),"nearby_lines":sorted(nearby),"recurrence_days":dates,"hypotheses":hypotheses,"recommendations":recommendations,"related_short":short,"points":[{"id":k,"longitude":coords[k][0],"latitude":coords[k][1],"observation_count":n} for k,n in sorted(Counter(x["stop_id"] for x in members).items())],"analysis_mode":"deterministic","conclusion":"human_review_required"}

from statistics import median
@router.get("/planning-profile")
def planning_profile(line:str=Query(min_length=1,max_length=32),day:str=Query(pattern="^2026-11-(07|14|21)$"),direction:str=Query(pattern="^[01]$")):
    d,_,_=_catalog()
    rank=next((r for r in d["rankings"] if r["line"]==line and r["date"]==day and r["direction_id"]==direction),None)
    if rank is None:raise HTTPException(404,"Ranking not found")
    rows=[x for x in d["items"] if x["line"]==line and x["date"]==day and x["direction_id"]==direction]
    observed=median([x["interval_s"] for x in rows]) if rows else None
    nominal=median([x["nominal_s"] for x in rows]) if rows else None
    dates=sorted({x["date"] for x in d["items"] if x["line"]==line and x["direction_id"]==direction})
    return {"kind":"historical_planning_profile","historical_only":True,"line":line,"day":day,"direction":direction,"snapshot_sha256":RAW_SHA256,"source_run":SOURCE_RUN,"eligible_intervals":rank["eligible_intervals"],"nominal_long":rank["nominal_long"],"candidate_count":len(rows),"median_candidate_interval_s":observed,"median_candidate_nominal_s":nominal,"recurrence_days":dates,"intervention_verified":False,"steps":["Conferir cobertura de GPS e programação no período.","Validar os episódios com a operadora e fonte independente.","Somente depois, avaliar regularização ou revisão do quadro."]}
