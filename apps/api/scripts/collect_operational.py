"""Run on a persistent host, not inside a Vercel HTTP function."""
import argparse
import json
import os
import time
from datetime import datetime, timedelta, timezone
from mobility.adapters.http import JsonClient
from mobility.operational_ingest import MODES,collect_minute,minute_of,open_store,persist,prune,status

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--db",required=True)
    p.add_argument("--mode",choices=MODES,default="bus")
    p.add_argument("--interval",type=int,default=60)
    p.add_argument("--lag",type=int,default=3)
    p.add_argument("--retention-days",type=int,default=7)
    p.add_argument("--once",action="store_true")
    a=p.parse_args()
    if a.interval<60 or not 1<=a.lag<=15 or not 1<=a.retention_days<=30: p.error("invalid collection policy")
    key=os.environ.get("MOBILITY_VEHICLE_HMAC_KEY","").encode()
    if len(key)<32: p.error("configure a stable secret key of at least 32 bytes")
    clock=lambda:datetime.now(timezone.utc)
    reader=JsonClient(frozenset({"its.mobilidade.rio"}),timeout_s=8)
    db=open_store(a.db)
    try:
        while True:
            started=time.monotonic()
            target=minute_of(clock())-timedelta(minutes=a.lag)
            result=collect_minute(reader,a.mode,target,key,clock)
            persist(db,result)
            prune(db,clock(),a.retention_days)
            print(json.dumps(status(db,clock()),ensure_ascii=False),flush=True)
            if a.once: break
            time.sleep(max(1,a.interval-(time.monotonic()-started)))
    finally:
        db.close()

if __name__=="__main__": main()
