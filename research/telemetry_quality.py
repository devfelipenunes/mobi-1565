import json
import urllib.request
def get(url, max_bytes=32*1024*1024):
    req=urllib.request.Request(url, headers={"User-Agent":"mobi-1565-research/0.2"})
    with urllib.request.urlopen(req, timeout=25) as r:
        body=r.read(max_bytes+1)
    if len(body)>max_bytes: raise ValueError("size limit")
    return body

from collections import defaultdict, Counter
from datetime import datetime, timezone, timedelta
from urllib.parse import urlencode
import math, statistics, time
FIELDS=("shape_id","trip_id","route_id","direction_id","velocidade","hdop","quantidade_satelites","datetime_envio","datetime_servidor","id_equipamento","sequencial_equipamento")
def ts(value):
    try:
        d=datetime.fromisoformat(str(value).replace("Z","+00:00"))
        return d.timestamp() if d.tzinfo else None
    except (ValueError,TypeError,OverflowError): return None
def profile(rows):
    groups=defaultdict(list)
    for r in rows: groups[(str(r.get("modo")),str(r.get("fornecedor")))].append(r)
    output=[]
    for (mode,provider),rs in sorted(groups.items()):
        counts={k:sum(r.get(k) not in (None,"") for r in rs) for k in FIELDS}
        lags=[]; negative=0; invalid=0
        for r in rs:
            a,b=ts(r.get("datetime")),ts(r.get("datetime_servidor"))
            if a is not None and b is not None:
                if b>=a: lags.append(b-a)
                else: negative+=1
            try:
                lat,lon=float(r["latitude"]),float(r["longitude"])
                if not (math.isfinite(lat) and math.isfinite(lon) and -90<=lat<=90 and -180<=lon<=180): invalid+=1
            except (KeyError,TypeError,ValueError): invalid+=1
        keys=[(r.get("id_veiculo"),r.get("datetime")) for r in rs if r.get("id_veiculo") and r.get("datetime")]
        output.append({"mode":mode,"provider":provider,"rows":len(rs),"vehicles":len({x[0] for x in keys}),
                       "present":counts,"repeated_vehicle_timestamp":len(keys)-len(set(keys)),
                       "invalid_coordinates":invalid,"lag_samples":len(lags),"negative_lag":negative,
                       "lag_median_seconds":statistics.median(lags) if lags else None,
                       "lag_p95_seconds":sorted(lags)[math.ceil(.95*len(lags))-1] if lags else None})
    return output
def main():
    now=datetime.now(timezone.utc).replace(second=0,microsecond=0)
    rows=[]; samples=[]
    for mode in ("onibus","brt","vlt"):
        for delta in (0,1,3):
            minute=(now-timedelta(minutes=delta)).isoformat().replace("+00:00","Z")
            try:
                p=json.loads(get("https://its.mobilidade.rio/v1/geolocalizacao/veiculos?"+urlencode({"modo":mode,"minuto_utc":minute,"limit":500})))
                rs=p["data"]; rows.extend(rs)
                samples.append({"mode":mode,"minute":minute,"rows":len(rs),"truncated":bool(p.get("next_cursor")),"providers":p.get("providers_status")})
            except Exception as e: samples.append({"mode":mode,"minute":minute,"error":type(e).__name__})
            time.sleep(.35)
    print(json.dumps({"samples":samples,"groups":profile(rows),"caveat":"First page only; sampled rows and repeated snapshots, not fleet-wide estimates."},indent=2))
if __name__=="__main__": main()
