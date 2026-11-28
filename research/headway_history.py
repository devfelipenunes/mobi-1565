import json, urllib.request, time
def get(url, cap=32*1024*1024):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"mobi-1565-research/0.3"}),timeout=25) as r:b=r.read(cap+1)
    if len(b)>cap:raise ValueError("size limit")
    return b
def emit(p):print(json.dumps(p,ensure_ascii=False,indent=2))

import csv,gzip,io,statistics,math,hashlib
from datetime import datetime
from collections import defaultdict
HASHES={"07":"690e54aa6962d8a6415d9b4525ef434cef8d9719597d02fdddd59a0f074c9391","14":"31fca1b73d5340d2e816daed2c48da058195e5ee55bc49687d20ce877d82a9f0","21":"290d8ed8e3bbbbfc110246908de3c0e6c44f76b6e788f60a9bcb37f42fea00b0"}
def gaps(rows):
    groups=defaultdict(set)
    for r in rows:
        if not all(r.get(k) for k in ("servico","shape_id","stop_id","stop_sequence","chegada_observada","id_veiculo")):continue
        t=datetime.fromisoformat(r["chegada_observada"].replace("Z","+00:00")).timestamp()
        groups[(r["servico"],r["shape_id"],r["stop_id"],r["stop_sequence"])].add((t,r["id_veiculo"]))
    values=[]
    for g in groups.values():
        a=sorted(g)
        if len(a)>=4:values.extend((y[0]-x[0])/60 for x,y in zip(a,a[1:]) if x[1]!=y[1] and y[0]>x[0])
    return {"groups":len(groups),"eligible_groups":sum(len(g)>=4 for g in groups.values()),"intervals":len(values),"median_min":round(statistics.median(values),2) if values else None,"over_20_min":sum(x>20 for x in values),"under_2_min":sum(x<2 for x in values),"p95_min":round(sorted(values)[math.ceil(.95*len(values))-1],2) if values else None}
def main():
    out={}
    for day,h in HASHES.items():
        b=get("https://raw.githubusercontent.com/jucmaluco/builders-day-rio/main/mobilidade/historico/chegadas-observadas-2026-11-"+day+".csv.gz")
        if hashlib.sha256(b).hexdigest()!=h:raise ValueError("hash mismatch")
        rows=list(csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj=io.BytesIO(b)),encoding="utf-8-sig")))
        out[day]={"rows":len(rows),**gaps(rows)}
    emit({"days":out,"caveat":"Observed passages only; coverage bias, shapes separated, groups with >=4 observations. Thresholds descriptive, not official violations."})
if __name__=="__main__":main()
