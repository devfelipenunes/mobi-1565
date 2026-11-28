"""One real bounded request, aggregate logs only, cache verified."""
import json,time
from mobility.prototype_recent import RecentCache,download_once
calls=0
def fetch():
    global calls
    calls+=1
    return download_once()
if __name__=="__main__":
    c=RecentCache(fetch=fetch);start=time.monotonic();a=c.read();b=c.read()
    assert calls==1 and a["received_at"]==b["received_at"]
    assert a["state"]=="recent" and a["total"]>0
    assert all(set(p)=={"id","latitude","longitude","observed_at"} for p in a["points"])
    print(json.dumps({"source":a["source"],"state":a["state"],"total":a["total"],"received_at":a["received_at"],"upstream_calls":calls,"duration_ms":round((time.monotonic()-start)*1000),"coverage_verified":False}))
