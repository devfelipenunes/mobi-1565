"""Independent proximity passage proxy; no future observations used during replay."""
import argparse,csv,gzip,io,json,math
from collections import defaultdict,Counter
from datetime import datetime,timezone
from pathlib import Path
from research.data_cycles import fetch,gtfs,table,ts,quant
EXAMPLES={
"483":("1d2c0d9fd764eb3424c8f4bc8613119f82ef9f2320034bca60170c75b51bf6b4","da769ffbbeaf80789f66d77213bd20fc643a43c3fed5ac92180e32384b08d6ce"),
"557":("ed171cb662aaee33f93b3a6c104a02b74894c7cc311e965769ed5754f077fc5b","5088b49b86b8211988dc4cdf2e5c1cb4ba2e190895cc80565b1d5eaf614221db"),
"629":("ec33deb86f6e8fcf9853dd94668e11fc060c82bf5bb09df0f38137b326522e4d","aac03b038f1208032fa85d8c906fa81312b5fe7b9320cfd95fef1beedb7fc4d7"),
"863":("3984519099bf30ffb275bbdca2fd059551c39dce69dbb338748e5834e5b3a28e","dd7d4f13a8af713dde76ba00f8c1e0e5b27aeb7e562da5331f93948a58524e4e"),
"867":("87d110be4dd2e93ce8a80eb05e4a1d0431f1bf83be5edcb2501d5b895fbc660a","d903e8bc8181f6aa4ce347b1096645e9b92494475942e6021c18ebc34385b3bb")}
def xy(lat,lon):return ((float(lon)+43.2)*102500,(float(lat)+22.9)*110540)
def gridkey(x,y):return (math.floor(x/100),math.floor(y/100))
def stop_grid(line):
    with gtfs() as z:
        trips={}
        for r in table(z,"trips.txt"):
            if r.get("trip_short_name")==line and r.get("shape_id"):trips.setdefault(r["shape_id"],r["trip_id"])
        lookup={t:s for s,t in trips.items()};shape_stops=defaultdict(set)
        for r in table(z,"stop_times.txt"):
            if r["trip_id"] in lookup:shape_stops[lookup[r["trip_id"]]].add(r["stop_id"])
        stops={r["stop_id"]:xy(r["stop_lat"],r["stop_lon"]) for r in table(z,"stops.txt") if r.get("stop_lat") and r.get("stop_lon")}
    grid=defaultdict(list)
    for s,ids in shape_stops.items():
        for stop in ids:
            if stop in stops:
                x,y=stops[stop];grid[(s,*gridkey(x,y))].append((stop,x,y))
    return grid
def replay(minutes,grid,radius,drop=False,clock_shift=False,duplicate=False):
    seen=set();last={};inside=defaultdict(set);events=defaultdict(list);c=Counter()
    for i,obj in enumerate(minutes):
        if drop and i%5==0:continue
        received=ts(obj["minuto_utc"])+60
        rows=obj["registros"]
        for r in (rows+rows if duplicate else rows):
            t=ts(r.get("datetime"));vid=r.get("id_veiculo");shape=r.get("shape_id")
            if t is None or not vid or not shape:continue
            if clock_shift and i%7==0:t+=10800
            if t>=received or received-t>300:c["rejected_time"]+=1;continue
            key=(vid,t)
            if key in seen:c["duplicate"]+=1;continue
            seen.add(key)
            if t<=last.get(vid,-math.inf):c["out_of_order"]+=1;continue
            last[vid]=t
            try:x,y=xy(r["latitude"],r["longitude"]);gx,gy=gridkey(x,y)
            except (ValueError,TypeError,KeyError,OverflowError):continue
            near=set()
            for a in range(gx-1,gx+2):
                for b in range(gy-1,gy+2):
                    for stop,sx,sy in grid.get((shape,a,b),()):
                        d=math.hypot(x-sx,y-sy)
                        if d<=radius:
                            near.add((shape,stop))
                            if (shape,stop) not in inside[vid]:events[(vid,shape,stop)].append((t,received))
                        elif d<=80 and (shape,stop) in inside[vid]:near.add((shape,stop))
            inside[vid]=near
    return events,c
def evaluate(events,truth):
    matched=0;err=[];latency=[];early=0;used=set()
    for k,rs in events.items():
        for t,available in rs:
            candidates=[(abs(t-v),i,v) for i,v in enumerate(truth.get(k,[])) if (k,i) not in used and abs(t-v)<=120]
            if not candidates:continue
            _,i,v=min(candidates);used.add((k,i));matched+=1;err.append(abs(t-v));latency.append(available-v);early+=available<v
    predicted=sum(map(len,events.values()));actual=sum(map(len,truth.values()))
    return {"proxy_events":predicted,"reference_arrivals":actual,"matched_within_120s":matched,"reference_recall":round(matched/actual,4) if actual else None,"proxy_match_rate":round(matched/predicted,4) if predicted else None,"abs_time_error_s":quant(err),"availability_minus_reference_s":quant(latency),"available_before_reference":early}
def run(line):
    gh,ah=EXAMPLES[line];prefix="exemplos/linha-"+line+"/"
    with gzip.GzipFile(fileobj=io.BytesIO(fetch(prefix+"gps.jsonl.gz",gh))) as f:raw=f.read(64*1024*1024+1)
    if len(raw)>64*1024*1024:raise ValueError("GPS cap")
    minutes=[json.loads(x) for x in raw.splitlines() if x]
    with io.StringIO(fetch(prefix+"chegadas-observadas.csv",ah).decode("utf-8-sig")) as f:
        truth=defaultdict(list)
        for r in csv.DictReader(f):truth[(r["id_veiculo"],r["shape_id"],r["stop_id"])].append(ts(r["chegada_observada"]))
    grid=stop_grid(line);cases={}
    for name,radius,drop,clock,dupe in [("20m",20,False,False,False),("40m",40,False,False,False),("60m",60,False,False,False),("drop_20pct_minutes",40,True,False,False),("clock_shift",40,False,True,False),("duplicate",40,False,False,True)]:
        events,c=replay(minutes,grid,radius,drop,clock,dupe);cases[name]={**evaluate(events,truth),"quality_rejections":dict(c)}
    assert cases["duplicate"]["matched_within_120s"]==cases["40m"]["matched_within_120s"]
    return {"line":line,"minute_buckets":len(minutes),"cases":cases,"caveat":"Proximity proxy, not official arrival algorithm; references derived from same GPS, not independent ground truth. One-to-one matching within 120s; synthetic drop/clock/duplicate stress. Availability conservatively uses end of receipt minute; proxy may be available before actual passage."}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("line",choices=list(EXAMPLES));r=run(p.parse_args().line)
    Path("replay-cycle.json").write_text(json.dumps(r,indent=2));print("REPLAY_CYCLE:"+json.dumps(r,separators=(",",":")))
