"""Trusted worker command; GTFS must be explicitly configured and versioned."""
import argparse,json
from datetime import datetime,timezone
from pathlib import Path
from mobility.operational_ingest import open_store,MODES
from mobility.operational_metrics import geometry,materialize

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--db",required=True)
    p.add_argument("--gtfs",required=True)
    p.add_argument("--mode",choices=MODES,default="bus")
    p.add_argument("--minutes",type=int,default=30)
    a=p.parse_args()
    with Path(a.gtfs).open("rb") as f:body=f.read(32*1024*1024+1)
    shapes,metadata,digest=geometry(body)
    if not shapes:raise ValueError("no unambiguous shapes")
    db=open_store(a.db)
    try:
        result=materialize(db,a.mode,datetime.now(timezone.utc),shapes,metadata,digest,a.minutes)
        print(json.dumps({k:v for k,v in result.items() if k!="candidates"}))
    finally:db.close()

if __name__=="__main__":main()
