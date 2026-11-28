"""Historical evidence drilldown; no incident confirmation or passenger inference."""
import base64,gzip,hashlib,io,json,math
from collections import Counter,defaultdict
from datetime import datetime
from functools import lru_cache
from copy import deepcopy
from fastapi import APIRouter,HTTPException,Query
from .cco_drill_asset import SOURCE_RUN,RAW_SHA256,RAW_BYTES,PACKED
from .cco_operational_detail import asset as summary,DAYS
from .investigation import _catalog
from .investigation_snapshot import RAW_SHA256 as LONG_SHA

router=APIRouter(prefix="/v1/operations/drilldown")
@lru_cache(maxsize=1)
def data():
    if not 0<RAW_BYTES<=6*1024*1024 or len(PACKED)>1500000:raise ValueError("drill bounds")
    with gzip.GzipFile(fileobj=io.BytesIO(base64.b64decode(PACKED,validate=True))) as z:raw=z.read(RAW_BYTES+1)
    if len(raw)!=RAW_BYTES or hashlib.sha256(raw).hexdigest()!=RAW_SHA256:raise ValueError("drill hash")
    d=json.loads(raw);s=summary()
    if d["schema_version"]!=1 or d["kind"]!="historical_operational_drilldown" or d["historical_only"] is not True or d["sources"]!=s["source_sha256"]:raise ValueError("drill source")
    eps={x["id"]:x for x in s["short_episodes"]};members=defaultdict(list);ids=set()
    for x in d["members"]:
        e=eps[x["episode_id"]]
        if x["id"] in ids or not 0<x["interval_s"]<min(120,.5*x["nominal_s"]) or abs(x["end_epoch"]-x["start_epoch"]-x["interval_s"])>1e-6 or not e["start_epoch"]<=x["start_epoch"]<=x["end_epoch"]<=e["end_epoch"]:raise ValueError("short member")
        ids.add(x["id"]);members[e["id"]].append(x)
    if len(ids)!=10954 or len(members)!=2105 or any(len(members[k])!=e["observations"] or len({x["stop_sequence"] for x in members[k]})!=e["stops"] for k,e in eps.items()):raise ValueError("member counts")
    for k,p in d["coordinates"].items():
        if len(p)!=2 or not all(map(math.isfinite,p)) or abs(p[0])>180 or abs(p[1])>90:raise ValueError("coord")
    cells=d["cells"];coverage=d["coverage"]
    if len(cells)!=1895 or len(coverage)!=602 or len(d["coordinates"])!=2210 or len({(x["date"],x["id"]) for x in cells})!=len(cells) or len({(x["date"],x["line"]) for x in coverage})!=len(coverage):raise ValueError("cardinality")
    for x in cells:
        if x["date"] not in DAYS or not 0<=x["long"]<=x["eligible"] or not 0<=x["short"]<=x["eligible"] or not 0<x["distinct_stops"]<=x["eligible"] or not 0<x["distinct_lines"]<=x["eligible"] or not math.isfinite(x["longitude"]) or not math.isfinite(x["latitude"]) or abs(x["longitude"])>180 or abs(x["latitude"])>90:raise ValueError("cell")
    for x in coverage:
        if x["date"] not in DAYS or any(x[k]<0 for k in ("valid","no_key","outside_band","ambiguous")) or x["total"]!=sum(x[k] for k in ("valid","no_key","outside_band","ambiguous")):raise ValueError("coverage")
    for day in DAYS:
        c=[x for x in coverage if x["date"]==day];g=[x for x in cells if x["date"]==day];rs=[x for x in s["line_metrics"] if x["date"]==day]
        if sum(x["valid"] for x in c)!=sum(x["eligible"] for x in g):raise ValueError("mapped denominator")
        if sum(x["valid"] for x in c)!=sum(x["eligible"] for x in rs) or sum(x["long"] for x in g)!=sum(x["long"] for x in rs) or sum(x["short"] for x in g)!=sum(x["short"] for x in rs):raise ValueError("daily reconciliation")
    if sum(x["total"] for x in coverage)!=123111 or sum(x["eligible"] for x in cells)!=102387:raise ValueError("totals")
    return d,eps,members
def meta(kind):
    return {"kind":kind,"historical_only":True,"source_run":SOURCE_RUN,"snapshot_sha256":RAW_SHA256}
def epoch(t):return datetime.fromisoformat(t.replace("Z","+00:00")).timestamp()
@router.get("/short-case")
def short_case(id:str=Query(min_length=24,max_length=24,pattern="^[a-f0-9]{24}$"),offset:int=Query(0,ge=0,le=10954)):
    d,eps,groups=data();e=eps.get(id)
    if not e:raise HTTPException(404,"Unknown short component")
    rows=groups[id];coords=d["coordinates"];counts=Counter(x["stop_id"] for x in rows)
    points=[{"id":k,"longitude":coords[k][0],"latitude":coords[k][1],"observation_count":n} for k,n in sorted(counts.items()) if k in coords]
    catalog,_,_=_catalog();by_stop=defaultdict(list)
    for x in rows:by_stop[x["stop_id"]].append(x)
    related=[]
    for x in catalog["items"]:
        if x["date"]!=e["date"] or x["line"]!=e["line"] or x["shape_id"]!=e["shape_id"] or x["direction_id"]!=e["direction"] or x["stop_id"] not in by_stop:continue
        a,b=epoch(x["start_utc"]),epoch(x["end_utc"])
        gaps=[max(0,a-y["end_epoch"],y["start_epoch"]-b) for y in by_stop[x["stop_id"]]]
        gap=min(gaps)
        if gap<=300:related.append({"id":x["id"],"stop_id":x["stop_id"],"interval_s":x["interval_s"],"nominal_s":x["nominal_s"],"start_utc":x["start_utc"],"end_utc":x["end_utc"],"gap_s":gap,"dual_reference":x["dual_reference"]})
    related.sort(key=lambda x:(x["gap_s"],x["id"]))
    return {**meta("cco_short_case"),"episode":deepcopy(e),"offset":offset,"limit":25,"total":len(rows),"has_more":offset+25<len(rows),"items":deepcopy(rows[offset:offset+25]),"points":points,"mapped_observations":sum(p["observation_count"] for p in points),"related_long_total":len(related),"related_long":related[:25],"long_snapshot_sha256":LONG_SHA,"relation":"same_day_line_shape_direction_stop_within_300_seconds_not_vehicle_identity","recommendation":"Review vehicle sequence and dispatch records; nearby long intervals are not proof of bunching."}
@router.get("/territory")
def territory(day:str,offset:int=Query(0,ge=0,le=2000)):
    if day not in DAYS:raise HTTPException(400,"Select a historical day")
    d,_,_=data();all_rows=[x for x in d["cells"] if x["date"]==day]
    rows=[{**x,"rate":round(x["long"]/x["eligible"],6)} for x in all_rows if x["eligible"]>=20 and x["distinct_stops"]>=3]
    rows.sort(key=lambda x:(-x["rate"],-x["eligible"],x["id"]))
    return {**meta("cco_territorial_rates"),"day":day,"total":len(rows),"offset":offset,"limit":25,"has_more":offset+25<len(rows),"items":rows[offset:offset+25],"all_cells":len(all_rows),"all_intervals":sum(x["eligible"] for x in all_rows),"ranked_intervals":sum(x["eligible"] for x in rows),"scope":"citywide_daily_1km_cells_min20_intervals_min3_stops"}
@router.get("/coverage")
def coverage(line:str=Query(min_length=1,max_length=32)):
    d,_,_=data()
    return {**meta("cco_line_reference_coverage"),"line":line,"items":[deepcopy(x) for x in d["coverage"] if x["line"]==line],"scope":"observed_intervals_reference_match_not_fleet_coverage"}
