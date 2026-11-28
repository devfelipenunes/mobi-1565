"""Causal projected crossing detector with bounded reordering. Reference is GPS-derived, not independent ground truth."""
import argparse,csv,gzip,io,json,math,heapq
from collections import defaultdict,Counter
from pathlib import Path
from research.data_cycles import fetch,gtfs,table,ts
from research.replay_data_cycles import EXAMPLES,xy,gridkey,evaluate

class Shape:
    def __init__(self,points):
        self.grid=defaultdict(list);along=0
        for a,b in zip(points,points[1:]):
            ax,ay=a;bx,by=b;dx,dy=bx-ax,by-ay;l=math.hypot(dx,dy)
            if not l:continue
            row=(ax,ay,dx,dy,l,along)
            for gx in range(math.floor(min(ax,bx)/100),math.floor(max(ax,bx)/100)+1):
                for gy in range(math.floor(min(ay,by)/100),math.floor(max(ay,by)/100)+1):self.grid[gx,gy].append(row)
            along+=l
        self.stops=[]
    def project(self,x,y,prev=None,window=(-150,2500),radius=80):
        gx,gy=gridkey(x,y);r=[]
        for a in range(gx-1,gx+2):
            for b in range(gy-1,gy+2):
                for ax,ay,dx,dy,l,s in self.grid.get((a,b),()):
                    t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/(l*l)));off=math.hypot(x-ax-t*dx,y-ay-t*dy)
                    if off<=radius:r.append((off,s+t*l))
        if not r:return None
        preferred=[p for p in r if prev is not None and prev+window[0]<=p[1]<=prev+window[1] and p[0]<=60]
        return min(preferred or r)
def load_shapes(line):
    with gtfs() as z:
        trips={}
        for r in table(z,"trips.txt"):
            if (line is None or r.get("trip_short_name")==line) and r.get("shape_id"):trips.setdefault(r["shape_id"],r["trip_id"])
        lookup={t:s for s,t in trips.items()};seq=defaultdict(list);pts=defaultdict(list)
        for r in table(z,"shapes.txt"):
            if r["shape_id"] in trips:pts[r["shape_id"]].append((int(r["shape_pt_sequence"]),xy(r["shape_pt_lat"],r["shape_pt_lon"])))
        for r in table(z,"stop_times.txt"):
            if r["trip_id"] in lookup:seq[lookup[r["trip_id"]]].append((int(r["stop_sequence"]),r["stop_id"]))
        stops={r["stop_id"]:xy(r["stop_lat"],r["stop_lon"]) for r in table(z,"stops.txt") if r.get("stop_lat") and r.get("stop_lon")}
    shapes={k:Shape([p for _,p in sorted(v)]) for k,v in pts.items()}
    for k,sh in shapes.items():
        prev=None
        for _,stop in sorted(seq[k]):
            if stop not in stops:continue
            p=sh.project(*stops[stop],prev,window=(-50,6000))
            if p is not None and (prev is None or p[1]>prev):
                sh.stops.append((p[1],stop));prev=p[1]
    return shapes
def replay(minutes,shapes,watermark=60,drop=False,shift=False,duplicate=False,flush=True):
    heap=[];seen=set();serial=0;states={};events=defaultdict(list);counts=Counter()
    def process(t,vid,s,x,y,available):
        old=states.get(vid)
        if old and t<=old["last"]:counts["late_discard"]+=1;return
        if not old or old["shape"]!=s:
            old={"shape":s,"last":t,"prev":None,"pair":None,"visited":set()}
            states[vid]=old
        old["last"]=t
        sh=shapes.get(s);p=sh.project(x,y,old["prev"],radius=60) if sh else None
        if p is None:old["pair"]=None;counts["off_or_unknown_shape"]+=1;return
        d=p[1]
        if old["prev"] is not None and d<old["prev"]-400:old["visited"].clear();old["pair"]=None
        pair=old["pair"]
        if pair:
            t0,d0=pair
            if 0<t-t0<=90 and 0<d-d0<=1500:
                for i,(sd,stop) in enumerate(sh.stops):
                    if i not in old["visited"] and d0<sd<=d:
                        old["visited"].add(i);observed=t0+(t-t0)*(sd-d0)/(d-d0)
                        events[(vid,s,stop)].append((observed,available))
        old["prev"]=d;old["pair"]=(t,d)
    end=0
    for i,obj in enumerate(minutes):
        end=ts(obj["minuto_utc"])+60
        if not(drop and i%5==0):
            rows=obj["registros"]
            for r in rows+rows if duplicate else rows:
                t=ts(r.get("datetime"));vid=r.get("id_veiculo");s=r.get("shape_id") or ""
                if t is None or not vid:continue
                if shift and i%7==0:t+=10800
                if t>=end or end-t>600:counts["rejected_time"]+=1;continue
                key=(vid,t)
                if key in seen:counts["duplicate"]+=1;continue
                seen.add(key)
                try:x,y=xy(r["latitude"],r["longitude"])
                except (ValueError,TypeError,KeyError):continue
                if not math.isfinite(x) or not math.isfinite(y):continue
                serial+=1;heapq.heappush(heap,(t,serial,vid,s,x,y))
        while heap and heap[0][0]<=end-watermark:
            t,_,vid,s,x,y=heapq.heappop(heap);process(t,vid,s,x,y,end)
    while flush and heap:
        t,_,vid,s,x,y=heapq.heappop(heap);process(t,vid,s,x,y,end+watermark)
    return events,counts
def run(line):
    gh,ah=EXAMPLES[line];prefix="exemplos/linha-"+line+"/"
    with gzip.GzipFile(fileobj=io.BytesIO(fetch(prefix+"gps.jsonl.gz",gh))) as f:raw=f.read(64*1024*1024+1)
    if len(raw)>64*1024*1024:raise ValueError("GPS cap")
    minutes=[json.loads(x) for x in raw.splitlines() if x];truth=defaultdict(list)
    for r in csv.DictReader(io.StringIO(fetch(prefix+"chegadas-observadas.csv",ah).decode("utf-8-sig"))):
        truth[(r["id_veiculo"],r["shape_id"],r["stop_id"])].append(ts(r["chegada_observada"]))
    shapes=load_shapes(line);cases={}
    for name,w,drop,shift,dup in [("w0",0,False,False,False),("w30",30,False,False,False),("w60",60,False,False,False),("w120",120,False,False,False),("drop20_w60",60,True,False,False),("clock_w60",60,False,True,False),("dupe_w60",60,False,False,True)]:
        events,c=replay(minutes,shapes,w,drop,shift,dup)
        cases[name]={**evaluate(events,truth),"rejections":dict(c)}
    assert cases["dupe_w60"]["matched_within_120s"]==cases["w60"]["matched_within_120s"]
    return {"line":line,"cases":cases,"caveat":"Shape projection with bounded event-time watermark and interpolation; all observations processed only after their receipt minute closes. Reference is calculated from the same GPS with similar geometry, not independent validation. Availability delay not event-alert latency; no tuning on hidden cases."}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("line",choices=list(EXAMPLES));r=run(p.parse_args().line);Path("projected-cycle.json").write_text(json.dumps(r,indent=2));print("PROJECTED_CYCLE:"+json.dumps(r,separators=(",",":")))
