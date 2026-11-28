"""Explicit opt-in, single-source GTFS worker. No scheduler automatically enabled."""
import argparse,json,os,time
from datetime import datetime,timezone
from pathlib import Path
from urllib.error import HTTPError
from mobility.operational_ingest import open_store,bind_source,prune,persist,stamp,minute_of
from mobility.operational_gtfs import download,RT_URL,trip_index,collect
from mobility.operational_metrics import geometry
from mobility.operational_checkpoint import advance

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--db",required=True);p.add_argument("--gtfs",required=True)
    p.add_argument("--once",action="store_true");p.add_argument("--interval",type=int,default=60)
    p.add_argument("--retention-days",type=int,default=7);p.add_argument("--incremental",action="store_true")
    a=p.parse_args()
    key=os.getenv("MOBILITY_VEHICLE_HMAC_KEY","").encode()
    if len(key)<32 or a.interval<60 or not 1<=a.retention_days<=30:p.error("invalid pilot configuration")
    with Path(a.gtfs).open("rb") as f:body=f.read(32*1024*1024+1)
    trips,digest=trip_index(body)
    if not trips:p.error("no exact trip associations")
    analytics=geometry(body) if a.incremental else None
    if analytics and not analytics[0]:p.error("no unambiguous geometries")
    db=open_store(a.db)
    try:
        bind_source(db,"gtfs.bus")
        while True:
            start=time.monotonic();delay=a.interval
            try:
                raw=download(RT_URL,16*1024*1024)
                now=datetime.now(timezone.utc)
                result=collect(db,raw,trips,key,now)
                print(json.dumps({**result,"gtfs_sha256":digest}),flush=True)
                if analytics:advance(db,"bus",now,*analytics)
            except (OSError,ValueError,OverflowError) as exc:
                now=datetime.now(timezone.utc)
                limited=isinstance(exc,HTTPError) and exc.code==429
                delay=max(delay,300) if limited else delay
                persist(db,dict(mode="bus",minute=stamp(minute_of(now)),collected=stamp(now),
                    state="rate_limited" if limited else "unavailable",pages=0,received=0,rejected=0,providers={},rows={}))
                print(json.dumps({"source":"gtfs.bus","state":"rate_limited" if limited else "unavailable"}),flush=True)
            prune(db,datetime.now(timezone.utc),a.retention_days)
            if a.once:break
            time.sleep(max(1,delay-(time.monotonic()-start)))
    finally:db.close()
if __name__=="__main__":main()
