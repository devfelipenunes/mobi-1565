"""Evaluate a completed observation period without inventing coverage or uptime."""
import argparse,json,sqlite3
from contextlib import closing
from datetime import datetime,timedelta,timezone
from pathlib import Path
from mobility.operational_ingest import stamp,minute_of
from mobility.domain import utc

def audit(db,start,end,mode="bus"):
    start,end=utc(start),utc(end)
    if start!=minute_of(start) or end!=minute_of(end) or not start<end or end-start>timedelta(days=7):
        raise ValueError("invalid observation period")
    count=int((end-start).total_seconds()/60)
    rows=db.execute("""SELECT minute,state,collected,received,rejected FROM attempts
        WHERE mode=? AND minute>=? AND minute<? AND collected<=? ORDER BY collected""",
        (mode,stamp(start),stamp(end),stamp(end))).fetchall()
    latest={r[0]:r for r in rows}
    states={}
    for r in latest.values():states[r[1]]=states.get(r[1],0)+1
    states["not_collected"]=count-len(latest)
    # A complete 24h attempt record alone does not establish independent coverage.
    return {"kind":"pilot_acceptance_evidence","mode":mode,"start":stamp(start),"end":stamp(end),
       "expected_minutes":count,"minutes_with_attempt":len(latest),"states":states,
       "records_received_latest_attempts":sum(r[3] for r in latest.values()),
       "records_rejected_latest_attempts":sum(r[4] for r in latest.values()),
       "24h_elapsed":end-start>=timedelta(hours=24),
       "coverage_verified":False,"production_accepted":False,
       "remaining_gates":["source terms and coverage","cost and capacity","independent field reference","recovery drill","production smoke"]}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--db",required=True)
    p.add_argument("--hours",type=int,default=24)
    a=p.parse_args()
    if not 1<=a.hours<=168:p.error("hours")
    end=minute_of(datetime.now(timezone.utc))
    with closing(sqlite3.connect(Path(a.db).resolve().as_uri()+"?mode=ro",uri=True)) as db:
        print(json.dumps(audit(db,end-timedelta(hours=a.hours),end),indent=2))
