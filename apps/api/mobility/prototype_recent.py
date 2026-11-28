"""Opt-in, on-demand GTFS display. No worker, database, static schedule or raw IDs."""
import json,secrets,threading,time
from datetime import datetime,timezone
from urllib.error import HTTPError
from urllib.request import Request,build_opener
from .adapters.http import NoRedirect
from .adapters.feeds import parse_time
from .operational_gtfs import RT_URL,normalize

MAX_AGE=180
MAX_POINTS=3000
MAX_BYTES=512*1024

def clock():return datetime.now(timezone.utc)
def download_once():
    request=Request(RT_URL,headers={"User-Agent":"mobi-1565/0.1","Accept":"application/x-protobuf"})
    with build_opener(NoRedirect()).open(request,timeout=4) as r:
        body=r.read(4*1024*1024+1)
    if len(body)>4*1024*1024:raise ValueError("feed size")
    return body

def decode_frame(body,received):
    # Existing bounded protobuf validation; no static GTFS association claimed.
    rows,_=normalize(body,{},secrets.token_bytes(32),received)
    latest={};conflicts=set()
    for observed,payload in rows.values():
        p=json.loads(payload);t=parse_time(observed);key=p["vehicle_token"]
        if (received-t).total_seconds()>MAX_AGE:continue
        old=latest.get(key)
        point=(t,p["latitude"],p["longitude"])
        if old is None or t>old[0]:latest[key]=point;conflicts.discard(key)
        elif t==old[0] and point!=old:conflicts.add(key)
    if len(latest)>MAX_POINTS:raise ValueError("frame count")
    points=[{"id":"recent-"+str(i),"latitude":p[1],"longitude":p[2],"observed_at":p[0].isoformat()} for i,p in enumerate(v for k,v in sorted(latest.items()) if k not in conflicts)]
    if len(json.dumps(points,separators=(",",":"),allow_nan=False).encode())>MAX_BYTES:raise ValueError("frame size")
    return points

class RecentCache:
    def __init__(self,fetch=download_once,now=clock,monotonic=time.monotonic):
        self.fetch=fetch;self.now=now;self.monotonic=monotonic
        self.lock=threading.Lock();self.until=0;self.received=None;self.points=None;self.failure="unavailable"
    def read(self):
        with self.lock:
            if self.monotonic()>=self.until:
                self.received=None;self.points=None
                delay=60
                try:
                    body=self.fetch();received=self.now();points=decode_frame(body,received)
                    self.received=received;self.points=points;self.failure=None
                except HTTPError as exc:
                    self.failure="rate_limited" if exc.code==429 else "unavailable"
                    if exc.code==429:delay=300
                    exc.close()
                except (OSError,ValueError,OverflowError):self.failure="unavailable"
                self.until=self.monotonic()+delay
            now=self.now()
            points=[p for p in self.points or [] if 0<=(now-parse_time(p["observed_at"])).total_seconds()<=MAX_AGE]
            if self.failure:state=self.failure
            elif not self.received or not 0<=(now-self.received).total_seconds()<=MAX_AGE:state="stale"
            elif not points:state="no_recent_observations"
            else:state="recent"
            if state!="recent":points=[]
            # Reindex after age filtering; never stable vehicle IDs.
            points=[{**p,"id":"recent-"+str(i)} for i,p in enumerate(points)]
            return {"kind":"gtfs_recent_display","source":"gtfs.bus","coverage_verified":False,"line_filter_supported":False,
                    "state":state,"checked_at":now.isoformat(),"received_at":self.received.isoformat() if self.received else None,
                    "max_age_seconds":MAX_AGE,"total":len(points) if state=="recent" else None,"points":points}

recent_cache=RecentCache()
