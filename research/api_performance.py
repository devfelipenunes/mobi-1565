"""Small repeated availability sample, not a load test or uptime SLA."""
import json, statistics, time
from datetime import datetime, timezone
from pathlib import Path
try:
    from .probe import probe
except ImportError:
    from probe import probe
IDS={"its.health","its.bus","gtfs.bus","gtfs.brt","gbfs.status","osrm.route","weather.current"}
def summarize(results):
    out={}
    for r in results:
        out.setdefault(r["id"],[]).append(r)
    return {k:{"attempts":len(rs),"http_200":sum(r.get("http_status")==200 for r in rs),
               "data_or_metadata":sum(r["state"] in ("data","metadata") for r in rs),
               "empty":sum(r["state"]=="empty" for r in rs),
               "states":[r["state"] for r in rs],
               "median_ms":statistics.median(r["elapsed_ms"] for r in rs),
               "max_ms":max(r["elapsed_ms"] for r in rs)} for k,rs in out.items()}
def main():
    specs=[r for r in json.loads(Path(__file__).with_name("endpoints.json").read_text()) if r["id"] in IDS]
    results=[]
    for cycle in range(3):
        for spec in specs:
            results.append(probe(spec,8));time.sleep(.5)
        if cycle<2: time.sleep(15)
    print(json.dumps({"checked_at":datetime.now(timezone.utc).isoformat(),"summary":summarize(results),"samples":results,"caveat":"Three sequential rounds, no SLA or p95 estimate; no load testing."},indent=2))
if __name__=="__main__":main()
