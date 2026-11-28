"""Explicit opt-in, single-source GTFS worker. No scheduler automatically enabled."""
import argparse,json,os,time,fcntl
from datetime import datetime,timezone,timedelta
from pathlib import Path
from urllib.error import HTTPError
from mobility.operational_ingest import open_store,bind_source,prune,persist,stamp,minute_of,bind_schedule
from mobility.adapters.feeds import parse_time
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
    # A second worker must not double-poll the same store. Kernel releases lock on exit.
    lock=Path(str(Path(a.db).resolve())+".collector.lock").open("a")
    try:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        lock.close();p.error("collector already running for this database")
    db=open_store(a.db)
    try:
        bind_source(db,"gtfs.bus")
        bind_schedule(db,digest)
        while True:
            start=time.monotonic();delay=a.interval
            limited_at=db.execute("SELECT MAX(collected) FROM attempts WHERE state='rate_limited'").fetchone()[0]
            if limited_at:
                remaining=(parse_time(limited_at)+timedelta(minutes=5)-datetime.now(timezone.utc)).total_seconds()
                if remaining>0:
                    if a.once:break
                    time.sleep(remaining)
            # Do not count cooldown sleep toward the next minimum polling interval.
            start=time.monotonic()
            result=None
            try:
                raw=download(RT_URL,16*1024*1024)
                now=datetime.now(timezone.utc)
                result=collect(db,raw,trips,key,now)
                print(json.dumps({**result,"gtfs_sha256":digest}),flush=True)
            except (OSError,ValueError,OverflowError) as exc:
                now=datetime.now(timezone.utc)
                limited=isinstance(exc,HTTPError) and exc.code==429
                delay=max(delay,300) if limited else delay
                persist(db,dict(mode="bus",minute=stamp(minute_of(now)),collected=stamp(now),
                    state="rate_limited" if limited else "unavailable",pages=0,received=0,rejected=0,providers={},rows={}))
                print(json.dumps({"source":"gtfs.bus","state":"rate_limited" if limited else "unavailable"}),flush=True)
            if analytics and result is not None:
                try:advance(db,"bus",datetime.now(timezone.utc),*analytics)
                except (ValueError,OverflowError):print("pilot analytics unavailable; source collection preserved",flush=True)
            prune(db,datetime.now(timezone.utc),a.retention_days)
            if a.once:break
            time.sleep(max(1,delay-(time.monotonic()-start)))
    finally:
        db.close();lock.close()
if __name__=="__main__":main()
