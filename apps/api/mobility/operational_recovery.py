"""Bounded recovery and receipt-causal telemetry aggregates for the pilot."""
from datetime import timedelta
from .operational_ingest import MODES, minute_of, stamp
from .domain import utc

def plan(db,mode,now,lag=3,lookback=10,budget=2):
    if mode not in MODES or not 1<=lag<=15 or not 1<=lookback<=15 or not 1<=budget<=3:
        raise ValueError("invalid recovery policy")
    now=utc(now)
    # Rate-limit cooldown is shared by modes, survives process restarts.
    last=db.execute("SELECT MAX(collected) FROM attempts WHERE state='rate_limited'").fetchone()[0]
    if last and last>stamp(now-timedelta(minutes=5)):
        return ()
    target=minute_of(now)-timedelta(minutes=lag)
    out=[]
    for i in range(lookback):
        minute=target-timedelta(minutes=i)
        attempts=db.execute("SELECT state,collected FROM attempts WHERE mode=? AND minute=? ORDER BY collected DESC LIMIT 3",(mode,stamp(minute))).fetchall()
        if not attempts:
            out.append(minute)
        elif (attempts[0][0] in ("pending","incomplete","unavailable","rate_limited")
              and len(attempts)<3 and attempts[0][1]<=stamp(now-timedelta(minutes=2))):
            out.append(minute)
        if len(out)>=budget: break
    return tuple(out)

def minute_summary(db,mode,start,end,cutoff):
    start,end,cutoff=utc(start),utc(end),utc(cutoff)
    if mode not in MODES or start!=minute_of(start) or end!=minute_of(end) or not start<end<=cutoff or end-start>timedelta(hours=2):
        raise ValueError("invalid summary window")
    # Only observations actually available by cutoff, excluding legacy rows with unknown receipt.
    counts=dict(db.execute("""SELECT minute,COUNT(*) FROM observations
       WHERE mode=? AND minute>=? AND minute<? AND first_collected<=? AND observed<=?
       GROUP BY minute""",(mode,stamp(start),stamp(end),stamp(cutoff),stamp(cutoff))))
    attempts=db.execute("""SELECT minute,state,collected,received,rejected FROM attempts
       WHERE mode=? AND minute>=? AND minute<? AND collected<=? ORDER BY collected""",
       (mode,stamp(start),stamp(end),stamp(cutoff))).fetchall()
    latest={a[0]:a for a in attempts}
    frames=[]
    t=start
    while t<end:
        k=stamp(t)
        a=latest.get(k)
        frames.append({"minute":k,"state":a[1] if a else "not_collected",
           "collected_at":a[2] if a else None,"received":a[3] if a else None,
           "rejected":a[4] if a else None,"unique_observations":counts.get(k) if k in counts else (0 if a and a[1]=="observed" else None)})
        t+=timedelta(minutes=1)
    return {"kind":"receipt_causal_collection_summary","mode":mode,"cutoff":stamp(cutoff),
       "coverage_verified":False,"metric_scope":"stored telemetry observations, not fleet or stop arrivals","frames":frames}
