"""Versioned exact stop geometry for historical CCO candidates. No inference/live GPS."""
import base64,gzip,hashlib,json,math
from pathlib import Path
from research.data_cycles import gtfs,table,GTFS
from mobility.investigation import _catalog
from mobility.investigation_snapshot import RAW_SHA256

def build():
    d,_,_=_catalog()
    needed={x["stop_id"] for x in d["items"]}
    coords={}
    with gtfs() as z:
        for r in table(z,"stops.txt"):
            k=r.get("stop_id")
            if k not in needed:continue
            lon,lat=float(r["stop_lon"]),float(r["stop_lat"])
            if not(math.isfinite(lon) and math.isfinite(lat) and -180<=lon<=180 and -90<=lat<=90):raise ValueError("invalid coordinates")
            p=[lon,lat]
            if k in coords and coords[k]!=p:raise ValueError("conflicting stop coordinates")
            coords[k]=p
    result={"schema_version":1,"historical_only":True,"catalog_sha256":RAW_SHA256,"gtfs_sha256":GTFS,"source":"https://github.com/jucmaluco/builders-day-rio/blob/main/mobilidade/referencias/gtfs_schedule.zip","candidate_observations":len(d["items"]),"mapped_observations":sum(x["stop_id"] in coords for x in d["items"]),"distinct_stops":len(needed),"mapped_stops":len(coords),"coordinates":coords}
    return result
if __name__=="__main__":
    r=build()
    raw=json.dumps(r,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
    if len(raw)>512*1024:raise ValueError("geometry limit")
    Path("cco-stop-geometry.json").write_bytes(raw)
    packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
    print("CCO_GEOM_META:"+json.dumps({k:v for k,v in r.items() if k!="coordinates"}|{"sha256":hashlib.sha256(raw).hexdigest(),"raw_bytes":len(raw),"encoded_length":len(packed)}))
    for i in range(0,len(packed),1000):print("CCO_GEOM_PACK:"+packed[i:i+1000])
