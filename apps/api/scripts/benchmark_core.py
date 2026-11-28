"""Deterministic synthetic baseline; not a live source benchmark."""
import json,time,tracemalloc
from datetime import datetime,timezone,timedelta
from mobility.analytics import nearest,window_counts
from mobility.domain import GeoPoint,SourceRef

def measure(fn):
    tracemalloc.start()
    start=time.perf_counter()
    result=fn()
    elapsed=time.perf_counter()-start
    _,peak=tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {"elapsed_ms":round(elapsed*1000,3),"python_peak_bytes":peak,"result_count":len(result)}

def run():
    out=[]
    t=datetime(2026,11,28,tzinfo=timezone.utc)
    for n in (1000,10000,50000):
        points=[(SourceRef("fixture",str(i)),GeoPoint(-22.9+(i%100)/10000,-43.2+(i%200)/10000)) for i in range(n)]
        times=[t+timedelta(seconds=i%3600) for i in range(n)]
        out.append({"n":n,"nearest":measure(lambda:nearest(GeoPoint(-22.9,-43.2),points,10)),"buckets":measure(lambda:window_counts(times,t,t+timedelta(hours=1),60))})
    return out
if __name__=="__main__":print(json.dumps(run(),indent=2))
