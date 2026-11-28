"""Promoted bounded projection kernel from research/projected_replay and incremental_replay.
No independent field validation; preserve research parameters and receipt causality.
"""
import heapq,math,json,hashlib
from collections import Counter,defaultdict,deque
from .adapters.feeds import parse_time

def ts(x):
    try:return parse_time(x).timestamp()
    except (TypeError,ValueError,OverflowError,AttributeError):return None

def xy(lat,lon):return ((float(lon)+43.2)*102500,(float(lat)+22.9)*110540)
def gridkey(x,y):return (math.floor(x/100),math.floor(y/100))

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

class Engine:
    def __init__(self,shapes,watermark=30,ttl=1800,max_seen=500000,max_vehicles=20000,max_pending=200000):
        if not 0<=watermark<=120 or ttl<600:raise ValueError("invalid config")
        self.shapes=shapes;self.watermark=watermark;self.ttl=ttl
        self.limits=(max_seen,max_vehicles,max_pending)
        self.end=None;self.serial=0;self.heap=[];self.seen=set();self.expiry=deque();self.states={};self.counts=Counter();self.peaks=Counter()
    def _process(self,t,vid,s,x,y,available,out):
        old=self.states.get(vid)
        if old and t<=old["last"]:self.counts["late_discard"]+=1;return
        if not old or old["shape"]!=s:
            old={"shape":s,"last":t,"prev":None,"pair":None,"visited":set()}
            self.states[vid]=old
        old["last"]=t
        sh=self.shapes.get(s);p=sh.project(x,y,old["prev"],radius=60) if sh else None
        if p is None:old["pair"]=None;self.counts["off_or_unknown_shape"]+=1;return
        d=p[1]
        if old["prev"] is not None and d<old["prev"]-400:old["visited"].clear();old["pair"]=None
        pair=old["pair"]
        if pair:
            t0,d0=pair
            if 0<t-t0<=90 and 0<d-d0<=1500:
                for i,(sd,stop) in enumerate(sh.stops):
                    if i not in old["visited"] and d0<sd<=d:
                        old["visited"].add(i);observed=t0+(t-t0)*(sd-d0)/(d-d0)
                        out.append((vid,s,stop,observed,available))
        old["prev"]=d;old["pair"]=(t,d)
    def step(self,obj):
        end=ts(obj["minuto_utc"])
        if end is None:raise ValueError("invalid receipt minute")
        end+=60
        if self.end is not None and end!=self.end+60:raise ValueError("nonconsecutive receipt bucket")
        self.end=end;out=[]
        # Expire by receipt age; observation acceptance is at most 600s old.
        while self.expiry and self.expiry[0][0]<=end-600:
            _,key=self.expiry.popleft();self.seen.remove(key)
        for vid,old in list(self.states.items()):
            if old["last"]<end-self.ttl:
                del self.states[vid];self.counts["state_expired"]+=1
        for r in obj["registros"]:
            t=ts(r.get("datetime"));vid=r.get("id_veiculo");s=r.get("shape_id") or ""
            if t is None or not vid:continue
            if t>=end or end-t>600:self.counts["rejected_time"]+=1;continue
            key=(vid,t)
            if key in self.seen:self.counts["duplicate"]+=1;continue
            if len(self.seen)>=self.limits[0]:raise OverflowError("dedup capacity; invalidate stream")
            self.seen.add(key);self.expiry.append((end,key))
            try:x,y=xy(r["latitude"],r["longitude"])
            except (ValueError,TypeError,KeyError):continue
            if not math.isfinite(x) or not math.isfinite(y):continue
            if len(self.heap)>=self.limits[2]:raise OverflowError("pending capacity; invalidate stream")
            self.serial+=1;heapq.heappush(self.heap,(t,self.serial,vid,s,x,y))
        self.peaks["pending"]=max(self.peaks["pending"],len(self.heap))
        while self.heap and self.heap[0][0]<=end-self.watermark:
            t,_,vid,s,x,y=heapq.heappop(self.heap)
            if vid not in self.states and len(self.states)>=self.limits[1]:raise OverflowError("vehicle capacity; invalidate stream")
            self._process(t,vid,s,x,y,end,out)
        self.peaks["seen"]=max(self.peaks["seen"],len(self.seen))
        self.peaks["vehicles"]=max(self.peaks["vehicles"],len(self.states))
        return out
    def checkpoint(self):
        # Internal sensitive state: never export raw checkpoint as a public artifact.
        data={"version":1,"watermark":self.watermark,"ttl":self.ttl,"limits":self.limits,"end":self.end,"serial":self.serial,"heap":self.heap,"expiry":list(self.expiry),"states":{v:{**s,"visited":sorted(s["visited"])} for v,s in self.states.items()},"counts":dict(self.counts),"peaks":dict(self.peaks)}
        raw=json.dumps(data,separators=(",",":"),sort_keys=True,allow_nan=False).encode()
        if len(raw)>64*1024*1024:raise OverflowError("checkpoint size")
        return raw,hashlib.sha256(raw).hexdigest()
    @classmethod
    def restore(cls,shapes,raw,digest):
        if len(raw)>64*1024*1024 or hashlib.sha256(raw).hexdigest()!=digest:raise ValueError("checkpoint integrity")
        x=json.loads(raw)
        if x["version"]!=1:raise ValueError("checkpoint version")
        o=cls(shapes,x["watermark"],x["ttl"],*x["limits"])
        o.end=x["end"];o.serial=x["serial"];o.heap=[tuple(v) for v in x["heap"]];heapq.heapify(o.heap)
        o.expiry=deque((t,tuple(k)) for t,k in x["expiry"]);o.seen={k for _,k in o.expiry}
        o.states={v:{**s,"visited":set(s["visited"])} for v,s in x["states"].items()}
        if len(o.seen)!=len(o.expiry) or any(n>limit for n,limit in zip((len(o.seen),len(o.states),len(o.heap)),o.limits)):raise ValueError("checkpoint bounds")
        o.counts=Counter(x["counts"]);o.peaks=Counter(x["peaks"])
        return o

