"""D09/D11/D12/D15/D16: retrospective contextual evidence; no hidden labels."""
import json,statistics,math
from collections import defaultdict,Counter
from datetime import date,datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from research.data_cycles import gtfs,table,index,seconds,ARR,arrival_groups,intervals,quant
TZ=ZoneInfo("America/Sao_Paulo")
def active_services(calendar,exceptions,day):
    d=day.strftime("%Y%m%d")
    active={r["service_id"] for r in calendar if r["start_date"]<=d<=r["end_date"] and r[day.strftime("%A").lower()]=="1"}
    for r in exceptions:
        if r["date"]!=d:continue
        if r["exception_type"]=="1":active.add(r["service_id"])
        elif r["exception_type"]=="2":active.discard(r["service_id"])
    return active
def load():
    with gtfs() as z:
        trips,_,_=index(z)
        cal=list(table(z,"calendar.txt"));exc=list(table(z,"calendar_dates.txt")) if "calendar_dates.txt" in z.namelist() else []
        active={d:active_services(cal,exc,date(2026,11,int(d))) for d in ARR}
        freq=defaultdict(list)
        for r in table(z,"frequencies.txt"):
            if r["trip_id"] in trips:freq[r["trip_id"]].append((seconds(r["start_time"]),seconds(r["end_time"]),int(r["headway_secs"])))
        rows=defaultdict(list)
        for r in table(z,"stop_times.txt"):
            if r["trip_id"] in freq:rows[r["trip_id"]].append((int(r["stop_sequence"]),r["stop_id"],seconds(r["arrival_time"]),seconds(r["departure_time"])))
        slots={d:defaultdict(set) for d in ARR}
        for tid,rs in rows.items():
            rs.sort();origin=rs[0][3];tr=trips[tid];direction=tr.get("direction_id","")
            for seq,stop,at,_ in rs:
                k=(tr.get("trip_short_name",""),tr.get("shape_id",""),stop,str(seq))
                for d in ARR:
                    if tr["service_id"] in active[d]:
                        for start,end,h in freq[tid]:
                            slots[d][k].add((tid,start+at-origin,end+at-origin,h,direction))
        return slots,{d:len(s) for d,s in active.items()},len(exc)
def reference(slots,a,b):
    if not slots:return "no_key",None
    cov=[x for x in slots if x[1]<=a<=b<x[2] and x[3]>0]
    if not cov:return "outside_band",None
    if len(cov)!=1 or cov[0][4] not in ("0","1"):return "ambiguous",None
    return "valid",cov[0]
def ewt(values,h):
    return sum(v*v for v in values)/(2*sum(values))-h/2 if values and sum(values)>0 else None
def local_s(t):
    d=datetime.fromtimestamp(t,TZ);return d.hour*3600+d.minute*60+d.second+d.microsecond/1e6
def run():
    slots,active,exceptions=load();prior=defaultdict(list);prior_bins=defaultdict(list);by_day={};common={}
    for day in ARR:
        _,_,groups=arrival_groups(day);counts=Counter();cross=Counter();ratio=[];eligible={};bands=defaultdict(list);history_errors=[];history_bins_errors=[];byline=defaultdict(Counter);sensitivity=Counter();updates=[]
        for k,g in groups.items():
            if len(g)<4:continue
            seq=intervals(g);had=[]
            for a,b,delta in seq:
                counts["total"]+=1;category,ref=reference(slots[day].get(k),local_s(a),local_s(b));counts[category]+=1
                hist=prior.get(k,[]);bin_key=(k,int(local_s(a)//1800));hb=prior_bins.get(bin_key,[])
                has_hist=len(hist)>=3
                if has_hist:
                    counts["historical_valid"]+=1;med=statistics.median(hist);historical=delta>max(1200,2*med);history_errors.append(abs(delta-med)/60)
                if len(hb)>=3:
                    counts["historical_bin_valid"]+=1;history_bins_errors.append(abs(delta-statistics.median(hb))/60)
                updates.append((k,bin_key,delta))
                for threshold in (600,900,1200,1800):
                    if delta>threshold:sensitivity[str(threshold)]+=1
                if ref is None:continue
                tid,st,en,h,direction=ref;rr=delta/h;ratio.append(rr);nominal=rr>2
                counts["gtfs_above_2x"]+=nominal;counts["gtfs_below_half"]+=rr<.5
                had.append(nominal);line=byline[(k[0],direction)];line["n"]+=1;line["above"]+=nominal
                if has_hist:cross[f"nominal_{int(nominal)}_historical_{int(historical)}"]+=1
                bands[(k,tid,st,en,h)].append(delta)
            if had:eligible[k]=any(had)
        for k,bk,v in updates:prior[k].append(v);prior_bins[bk].append(v)
        qualified=[(v,k[-1]) for k,v in bands.items() if len(v)>=3]
        ewt_values=[ewt(v,h)/60 for v,h in qualified]
        weight=sum(sum(v) for v,h in qualified)
        weighted=sum(ewt(v,h)*sum(v) for v,h in qualified)/weight/60 if weight else None
        common[day]=eligible
        by_day[day]={"counts":dict(counts),"dual_reference":dict(cross),"ratio":quant(ratio),"historical_error_min":quant(history_errors),"historical_halfhour_error_min":quant(history_bins_errors),"threshold_sensitivity":dict(sensitivity),"ewt_strata":len(qualified),"ewt_intervals":sum(len(v) for v,h in qualified),"ewt_median_minutes":quant(ewt_values),"time_weighted_ewt_minutes":round(weighted,3) if weighted is not None else None,"line_direction_groups":len(byline),"line_direction_min20":sum(x["n"]>=20 for x in byline.values())}
    keys=set.intersection(*(set(x) for x in common.values()))
    return {"days":by_day,"active_services":active,"calendar_exception_rows":exceptions,"common_valid_groups":len(keys),"normalized_recurrence":dict(Counter(sum(common[d][k] for d in ARR) for k in keys)),"caveat":"Strict unique trip-band and valid direction; identical bands from different trip IDs are ambiguous; only complete intervals, >=3 intervals per EWT stratum; time-weighted proxy not passenger-weighted. Historical reference strictly prior days; no independent labels or cancellation claims."}
if __name__=="__main__":
    r=run();Path("contextual.json").write_text(json.dumps(r,indent=2));print("CONTEXTUAL:"+json.dumps(r,separators=(",",":")))
