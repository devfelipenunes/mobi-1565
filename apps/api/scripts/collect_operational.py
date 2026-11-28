"""Run on a persistent host, not inside a Vercel HTTP function."""
import argparse
import json
import os
import time
from datetime import datetime, timedelta, timezone
from mobility.adapters.http import JsonClient
from mobility.operational_recovery import plan
from mobility.operational_ingest import MODES,collect_minute,minute_of,open_store,persist,prune,status,bind_source

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--db",required=True)
    p.add_argument("--mode",choices=MODES,default="bus")
    p.add_argument("--interval",type=int,default=60)
    p.add_argument("--lag",type=int,default=3)
    p.add_argument("--retention-days",type=int,default=7)
    p.add_argument("--once",action="store_true")
    p.add_argument("--lookback",type=int,default=1)
    p.add_argument("--budget",type=int,default=1)
    p.add_argument("--gtfs",help="Optional trusted GTFS file for pilot metrics")
    p.add_argument("--incremental",action="store_true",help="Opt in to durable checkpoint pilot; single writer")
    a=p.parse_args()
    if a.interval<60 or not 1<=a.lag<=15 or not 1<=a.retention_days<=30 or not 1<=a.lookback<=15 or not 1<=a.budget<=3: p.error("invalid collection policy")
    key=os.environ.get("MOBILITY_VEHICLE_HMAC_KEY","").encode()
    if len(key)<32: p.error("configure a stable secret key of at least 32 bytes")
    clock=lambda:datetime.now(timezone.utc)
    class PacedReader:
        def __init__(self):
            self.client=JsonClient(frozenset({"its.mobilidade.rio"}),timeout_s=8)
            self.last=None
        def read(self,url):
            if self.last is not None: time.sleep(max(0,1-(time.monotonic()-self.last)))
            self.last=time.monotonic()
            return self.client.read(url)
    reader=PacedReader()
    analytics=None
    if a.incremental and not a.gtfs:p.error("--incremental requires --gtfs")
    if a.gtfs:
        from pathlib import Path
        from mobility.operational_metrics import geometry,materialize
        with Path(a.gtfs).open("rb") as f:analytics=geometry(f.read(32*1024*1024+1))
        if not analytics[0]:p.error("no unambiguous GTFS shapes")
    db=open_store(a.db)
    try:
        bind_source(db,"its")
        while True:
            started=time.monotonic()
            for target in plan(db,a.mode,clock(),a.lag,a.lookback,a.budget):
                result=collect_minute(reader,a.mode,target,key,clock)
                persist(db,result)
                if result["state"] in ("rate_limited","unavailable"): break
            prune(db,clock(),a.retention_days)
            if analytics:
                try:
                    if a.incremental:
                        from mobility.operational_checkpoint import advance
                        advance(db,a.mode,clock(),*analytics)
                    else:materialize(db,a.mode,clock(),*analytics)
                except (ValueError,OverflowError):print("pilot metrics unavailable: validation or capacity",flush=True)
            print(json.dumps(status(db,clock()),ensure_ascii=False),flush=True)
            if a.once: break
            time.sleep(max(1,a.interval-(time.monotonic()-started)))
    finally:
        db.close()

if __name__=="__main__": main()
