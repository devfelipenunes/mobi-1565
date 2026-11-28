"""Reproducible historical evidence, no access to hidden evaluation labels."""
import argparse,csv,gzip,hashlib,io,json,lzma,math,statistics,time,zipfile
from collections import Counter,defaultdict
from datetime import datetime,timezone
from pathlib import Path
from urllib.request import Request,build_opener,HTTPRedirectHandler
BASE="https://raw.githubusercontent.com/jucmaluco/builders-day-rio/main/mobilidade/"
GPS={"07":"497f9b3b808b51b15cfb89e15b8cfd18527c52e983ecb7d58ef6b89c83fb7791","14":"cd72021f1c592ad5f4d061ffb6a1c0045da8a9204cb429f8eccc6e3f7bc82aae","21":"9508e348a320bb05ba73cd47b373ef94f89abfe5489e488a2c89f3a5bb9e9869"}
ARR={"07":"690e54aa6962d8a6415d9b4525ef434cef8d9719597d02fdddd59a0f074c9391","14":"31fca1b73d5340d2e816daed2c48da058195e5ee55bc49687d20ce877d82a9f0","21":"290d8ed8e3bbbbfc110246908de3c0e6c44f76b6e788f60a9bcb37f42fea00b0"}
GTFS="a99f925460e7628b6eeecb9952430542c06b3e2800afa8ba7f9765fd2e6f26f1"
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args):return None
def fetch(path,digest,cap=32*1024*1024):
    with build_opener(NoRedirect()).open(Request(BASE+path,headers={"User-Agent":"mobi-1565-data-audit/1"}),timeout=60) as r:
        body=r.read(cap+1)
    if len(body)>cap or hashlib.sha256(body).hexdigest()!=digest:raise ValueError("size or hash mismatch: "+path)
    return body
def ts(x):
    try:
        d=datetime.fromisoformat(x.replace("Z","+00:00"))
        return d.timestamp() if d.tzinfo else None
    except (ValueError,AttributeError,TypeError,OverflowError):return None
def quant(values):
    if not values:return None
    a=sorted(values);return {"n":len(a),"p50":round(statistics.median(a),2),"p90":round(a[math.ceil(.9*len(a))-1],2),"p95":round(a[math.ceil(.95*len(a))-1],2)}
def gtfs():
    z=zipfile.ZipFile(io.BytesIO(fetch("referencias/gtfs_schedule.zip",GTFS)))
    entries=z.infolist()
    if len(entries)>128 or len({x.filename for x in entries})!=len(entries) or any(x.flag_bits&1 for x in entries) or sum(x.file_size for x in entries)>768*1024*1024:raise ValueError("GTFS archive limits")
    return z
def table(z,name):
    with z.open(name) as f:
        yield from csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig"))
def index(z):
    trips={r["trip_id"]:r for r in table(z,"trips.txt")}
    shapes=defaultdict(set)
    for r in trips.values():
        if r.get("shape_id"):shapes[r["shape_id"]].add((r["route_id"],r.get("direction_id",""),r.get("trip_short_name","")))
    return trips,shapes,{r["route_id"] for r in table(z,"routes.txt")}
def gps_cycle(day):
    with gtfs() as z:trips,shapes,routes=index(z)
    body=fetch("historico/gps-2026-11-"+day+".jsonl.xz",GPS[day])
    counts=Counter();modes=defaultdict(Counter);providers=defaultdict(Counter);vehicles=set();lines=set();seen=set();last={};line_by_vehicle=defaultdict(set);delay=Counter();minutes=[];gaps=Counter();per_minute=[];total_bytes=0
    started=time.monotonic()
    with lzma.LZMAFile(io.BytesIO(body)) as f:
        while True:
            raw=f.readline(32*1024*1024+1)
            if not raw:break
            total_bytes+=len(raw)
            if len(raw)>32*1024*1024 or total_bytes>1024*1024*1024:raise ValueError("GPS decompression bound")
            obj=json.loads(raw);minute=ts(obj["minuto_utc"]);records=obj["registros"]
            if minute is None or (minutes and minute<=minutes[-1]):raise ValueError("minute ordering")
            minutes.append(minute);mc=Counter()
            for r in records:
                counts["rows"]+=1;mc["rows"]+=1
                mode=str(r.get("modo") or "unknown");provider=str(r.get("fornecedor") or "unknown");m=modes[mode];p=providers[provider]
                m["rows"]+=1;p["rows"]+=1
                vid=r.get("id_veiculo");line=r.get("servico");t=ts(r.get("datetime"))
                if vid:vehicles.add(vid)
                if line:lines.add(line)
                if vid and line:line_by_vehicle[vid].add(line)
                shape=r.get("shape_id");trip=r.get("trip_id");route=r.get("route_id")
                for key,value,valid in (("shape",shape,shapes),("trip",trip,trips),("route",route,routes)):
                    if value:counts[key+"_present"]+=1
                    if value in valid:counts[key+"_matched"]+=1;m[key+"_matched"]+=1;p[key+"_matched"]+=1
                if shape in shapes:
                    if len(shapes[shape])==1:counts["shape_unique_route_direction_service"]+=1
                    if line and any(x[2]==line for x in shapes[shape]):counts["shape_service_match"]+=1
                    if trip in trips and trips[trip].get("shape_id")!=shape:counts["trip_shape_conflict"]+=1
                try:
                    lat,lon=float(r["latitude"]),float(r["longitude"])
                    if not (math.isfinite(lat) and math.isfinite(lon) and -90<=lat<=90 and -180<=lon<=180):raise ValueError()
                except (ValueError,KeyError,TypeError):counts["invalid_coordinates"]+=1
                if t is None:counts["invalid_time"]+=1;continue
                lag=minute-t
                delay[str(math.floor(lag/60)) if abs(lag)<7200 else "outside_2h"]+=1
                # minute is bucket start, receipt is only known within the minute.
                if lag < -60:counts["future_beyond_receipt_minute"]+=1
                if lag>120:counts["older_than_2m_at_receipt_bucket"]+=1
                if lag>300:counts["older_than_5m_at_receipt_bucket"]+=1
                if vid:
                    key=(vid,t)
                    if key in seen:counts["duplicate_vehicle_time"]+=1;continue
                    seen.add(key)
                    prev=last.get(vid)
                    if prev is not None:
                        if t<prev:counts["out_of_order_receipt"]+=1
                        elif t>prev:gaps[str(min(600,int(t-prev)))]+=1
                    last[vid]=max(prev or t,t)
                if shape in shapes and -60<=lag<=120:mc["matched_and_recent"]+=1
            per_minute.append(mc)
    return {"day":day,"counts":dict(counts),"vehicles":len(vehicles),"services":len(lines),"switching_services":sum(len(s)>1 for s in line_by_vehicle.values()),"minutes":len(minutes),"missing_minute_buckets":int((minutes[-1]-minutes[0])/60)+1-len(minutes),"modes":dict(modes),"providers":dict(providers),"rows_per_minute":quant([x["rows"] for x in per_minute]),"matched_recent_per_minute":quant([x["matched_and_recent"] for x in per_minute]),"receipt_gap_histogram_s":dict(gaps),"receipt_age_minute_histogram":dict(delay),"elapsed_processing_s":round(time.monotonic()-started,2),"caveat":"Receipt bucket start, not exact arrival; duplicates keyed by vehicle/time, order of receipt not chronological GPS, shape match not proof of route operation."}
def arrival_groups(day):
    body=fetch("historico/chegadas-observadas-2026-11-"+day+".csv.gz",ARR[day])
    with gzip.GzipFile(fileobj=io.BytesIO(body)) as f:raw=f.read(64*1024*1024+1)
    if len(raw)>64*1024*1024:raise ValueError("arrival size")
    groups=defaultdict(set);rows=0;bad=0
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        rows+=1;t=ts(r["chegada_observada"])
        k=tuple(r[x] for x in ("servico","shape_id","stop_id","stop_sequence"))
        if t is None or not all(k) or not r["id_veiculo"]:bad+=1;continue
        groups[k].add((t,r["id_veiculo"]))
    return rows,bad,groups
def intervals(g):
    a=sorted(g)
    return [(x[0],y[0],y[0]-x[0]) for x,y in zip(a,a[1:]) if x[1]!=y[1] and y[0]>x[0]]
def arrival_cycle():
    all_days={};out={}
    for day in ARR:
        rows,bad,groups=arrival_groups(day);eligible={k:intervals(g) for k,g in groups.items() if len(g)>=4};all_days[day]=eligible
        values=[x[2]/60 for seq in eligible.values() for x in seq]
        out[day]={"rows":rows,"invalid_rows":bad,"groups":len(groups),"eligible_groups":len(eligible),"observed_vehicles":len({v for g in groups.values() for _,v in g}),"services":len({k[0] for k in groups}),"eligible_services":len({k[0] for k in eligible}),"intervals":len(values),"distribution_minutes":quant(values),"above_minutes":{str(t):sum(v>t for v in values) for t in (10,15,20,25,30,40)},"below_minutes":{str(t):sum(v<t for v in values) for t in (1,2,3,5)}}
    common=set.intersection(*(set(g) for g in all_days.values()))
    recur=Counter(sum(any(v[2]>1200 for v in all_days[d][k]) for d in ARR) for k in common)
    tests={}
    for held in ARR:
        train=[d for d in ARR if d!=held];train_keys=set(all_days[train[0]])&set(all_days[train[1]])
        errors=[];matches=0;total=sum(len(v) for v in all_days[held].values());large=[]
        for k,seq in all_days[held].items():
            if k not in train_keys:continue
            ref=[v[2] for d in train for v in all_days[d][k]]
            if len(ref)<6:continue
            med=statistics.median(ref)
            for _,_,s in seq:
                matches+=1;errors.append(abs(s-med)/60);large.append(s>max(1200,2*med))
        tests[held]={"heldout_intervals":total,"matched_historical_reference":matches,"absolute_deviation_minutes":quant(errors),"above_20m_and_twice_prior_median":sum(large)}
    return {"days":out,"eligible_groups_common_all_days":len(common),"long_interval_recurrence_days":dict(recur),"leave_one_day_out":tests,"caveat":"Same stop/shape groups; three 90-minute Saturdays; no ground truth for actual events. Held-out descriptive deviation, not ETA error or classifier accuracy."}
def seconds(s):
    h,m,x=map(int,s.split(":"));return 3600*h+60*m+x
def planned_cycle():
    with gtfs() as z:
        trips,shapes,routes=index(z)
        sat={r["service_id"] for r in table(z,"calendar.txt") if r.get("saturday")=="1"}
        # Record all Saturday frequency trip/stop offsets; multiple active trips are ambiguous.
        freq=defaultdict(list)
        for r in table(z,"frequencies.txt"):
            tr=trips.get(r["trip_id"])
            if tr and tr["service_id"] in sat:freq[r["trip_id"]].append((seconds(r["start_time"]),seconds(r["end_time"]),int(r["headway_secs"])))
        stop_rows=defaultdict(list)
        for r in table(z,"stop_times.txt"):
            if r["trip_id"] in freq:stop_rows[r["trip_id"]].append((int(r["stop_sequence"]),r["stop_id"],seconds(r["arrival_time"]),seconds(r["departure_time"])))
        index_stop=defaultdict(set)
        for tid,rs in stop_rows.items():
            rs.sort();origin=rs[0][3];tr=trips[tid]
            for seq,stop,arr,_ in rs:
                for start,end,headway in freq[tid]:
                    index_stop[(tr.get("trip_short_name",""),tr.get("shape_id",""),stop,str(seq))].add((start+arr-origin,end+arr-origin,headway))
    report={}
    for day in ARR:
        _,_,groups=arrival_groups(day);c=Counter();ratios=[];headways=[]
        for k,g in groups.items():
            if len(g)<4:continue
            slots=index_stop.get(k,())
            for a,b,delta in intervals(g):
                c["intervals"]+=1
                if not slots:c["no_schedule_key"]+=1;continue
                # 13:00 UTC = 10:00 BRT. Both endpoints must lie in the same band.
                local_a=(a-10800)%86400;local_b=(b-10800)%86400
                covering=[x for x in slots if x[0]<=local_a<=local_b<x[1] and x[2]>0]
                if not covering:c["outside_same_band"]+=1;continue
                if len(covering)!=1:c["ambiguous_bands"]+=1;continue
                h=covering[0][2];c["unambiguous_frequency_reference"]+=1
                ratios.append(delta/h);headways.append(h/60)
                if delta>2*h:c["greater_than_twice_reference"]+=1
                if delta<.5*h:c["less_than_half_reference"]+=1
        report[day]={"counts":dict(c),"planned_headway_minutes":quant(headways),"observed_to_reference_ratio":quant(ratios)}
    return {"days":report,"saturday_frequency_trips":len(freq),"indexed_stop_shape_keys":len(index_stop),"caveat":"Nominal Saturday weekly calendar only (not date exceptions), shifted trip frequencies, exact service/shape/stop/sequence, unique band only. Not combined service frequency, official compliance or trip cancellation."}
def main():
    p=argparse.ArgumentParser();p.add_argument("cycle",choices=["gps","arrivals","planned"]);p.add_argument("--day",choices=list(GPS));a=p.parse_args()
    r=gps_cycle(a.day) if a.cycle=="gps" else arrival_cycle() if a.cycle=="arrivals" else planned_cycle()
    if a.cycle=="gps":
        # Keep artifact detailed and stdout concise.
        short={k:v for k,v in r.items() if not k.endswith("histogram") and k not in ("receipt_gap_histogram_s","receipt_age_minute_histogram")}
    else:short=r
    Path("data-cycle.json").write_text(json.dumps(r,indent=2))
    print("DATA_CYCLE:"+json.dumps(short,ensure_ascii=False,separators=(",",":")))
if __name__=="__main__":main()
