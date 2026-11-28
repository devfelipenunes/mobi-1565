"""Generate a bounded, public, versioned GTFS route catalog. No raw GPS."""
import base64,hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from scripts.live_adapters import binary
from mobility.adapters.gtfs import Schedule
from mobility.network import gtfs_lines
URL="https://dados.mobilidade.rio/gtfs/schedule"
def run():
    body=binary(URL,32*1024*1024)
    rows=[]
    ids=set()
    for r in gtfs_lines(Schedule(body,"gtfs:rio")):
        if r.ref.identifier in ids: raise ValueError("duplicate route")
        ids.add(r.ref.identifier)
        rows.append([r.ref.identifier,r.short_name,r.long_name,r.route_type])
        if len(rows)>10000: raise ValueError("catalog too large")
    if not rows: raise ValueError("empty routes")
    result={"source":URL,"captured_at":datetime.now(timezone.utc).isoformat(),"archive_sha256":hashlib.sha256(body).hexdigest(),"rows":sorted(rows,key=lambda x:x[0])}
    raw=json.dumps(result,ensure_ascii=False,separators=(",",":")).encode()
    if len(raw)>512*1024: raise ValueError("catalog exceeds limit")
    Path("line-catalog.json").write_bytes(raw)
    encoded=base64.b64encode(raw).decode()
    print("CATALOG_COUNT:"+str(len(rows)))
    for i in range(0,len(encoded),800):print("CATALOG:"+encoded[i:i+800])
if __name__=="__main__":run()
