import json, urllib.request, time
def get(url, cap=32*1024*1024):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"mobi-1565-research/0.3"}),timeout=25) as r:
        b=r.read(cap+1)
    if len(b)>cap: raise ValueError("size limit")
    return b
def emit(p): print(json.dumps(p,ensure_ascii=False,indent=2))

from datetime import datetime,timezone,timedelta
from urllib.parse import urlencode
from collections import Counter
import statistics
def ts(s):
    try: return datetime.fromisoformat(s.replace("Z","+00:00")).timestamp()
    except (ValueError,AttributeError,TypeError): return None
def profile(rows):
    fields=("shape_id","trip_id","route_id","direction_id","hdop","datetime_servidor","datetime_envio","velocidade")
    lags=[];negative=0
    for r in rows:
        a,b=ts(r.get("datetime")),ts(r.get("datetime_servidor"))
        if a is not None and b is not None:
            if b>=a: lags.append(b-a)
            else: negative+=1
    return {"rows":len(rows),"present":{k:sum(r.get(k) not in (None,"") for r in rows) for k in fields},"providers":dict(Counter(str(r.get("fornecedor")) for r in rows)),"median_lag_s":statistics.median(lags) if lags else None,"negative_lags":negative}
def main():
    out={};now=datetime.now(timezone.utc).replace(second=0,microsecond=0)
    for provider,mode in (("conecta","onibus"),("conecta_sistema_rio","onibus"),("maxtrack","onibus"),("zirix","onibus"),("sonda","brt"),("jae","vlt")):
        samples=[];rows=[]
        for off in (1,2):
            minute=(now-timedelta(minutes=off)).isoformat().replace("+00:00","Z")
            try:
                p=json.loads(get("https://its.mobilidade.rio/v1/geolocalizacao/veiculos?"+urlencode({"modo":mode,"fornecedor":provider,"limit":500,"minuto_utc":minute})))
                rs=p["data"];rows.extend(rs);samples.append({"minute":minute,"rows":len(rs),"truncated":bool(p.get("next_cursor"))})
            except Exception as e:samples.append({"minute":minute,"error":type(e).__name__})
            time.sleep(.5)
        out[provider]={"samples":samples,**profile(rows)}
    emit({"providers":out,"caveat":"Requested filter may be ignored; check actual providers. First page only."})
if __name__=="__main__":main()
