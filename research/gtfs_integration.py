import json
import urllib.request
def get(url, max_bytes=32*1024*1024):
    req=urllib.request.Request(url, headers={"User-Agent":"mobi-1565-research/0.2"})
    with urllib.request.urlopen(req, timeout=25) as r:
        body=r.read(max_bytes+1)
    if len(body)>max_bytes: raise ValueError("size limit")
    return body

import csv, io, zipfile, time
from google.transit import gtfs_realtime_pb2
def static_index(body):
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        def read(name, key):
            with z.open(name) as f:
                return {r[key] for r in csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig")) if r.get(key)}
        return {"route":read("routes.txt","route_id"),"trip":read("trips.txt","trip_id"),"shape":read("shapes.txt","shape_id")}
def match(values, valid):
    values=list(values); present=[x for x in values if x]
    return {"total":len(values),"present":len(present),"exact_match":sum(x in valid for x in present)}
def rt_report(body, index, now):
    feed=gtfs_realtime_pb2.FeedMessage(); feed.ParseFromString(body)
    if not feed.IsInitialized(): raise ValueError("invalid feed")
    vehicles=[e.vehicle for e in feed.entity if e.HasField("vehicle")]
    ids=[v.vehicle.id for v in vehicles if v.vehicle.id]
    return {"entities":len(vehicles),"unique_vehicle_ids":len(set(ids)),"route":match((v.trip.route_id for v in vehicles),index["route"]),
            "trip":match((v.trip.trip_id for v in vehicles),index["trip"]),
            "feed_age_seconds":round(now-feed.header.timestamp) if feed.header.HasField("timestamp") else None},set(ids)
def main():
    index=static_index(get("https://dados.mobilidade.rio/gtfs/schedule"))
    report={"static":{k:len(v) for k,v in index.items()},"feeds":{}}
    for mode,itsmode in (("onibus","onibus"),("brt","brt")):
        try:
            data,ids=rt_report(get("https://dados.mobilidade.rio/gtfs/realtime/"+mode+"/vehicle-positions"),index,time.time())
            p=json.loads(get("https://its.mobilidade.rio/v1/geolocalizacao/veiculos?modo="+itsmode+"&limit=500"))
            rows=p["data"]; iid={str(r["id_veiculo"]) for r in rows if r.get("id_veiculo")}
            data["its_sample"]={"rows":len(rows),"truncated":bool(p.get("next_cursor")),"unique_ids":len(iid),"exact_vehicle_overlap":len(iid&ids),
                                **{k:match((r.get(k+"_id") for r in rows),index[k]) for k in index}}
            report["feeds"][mode]=data
        except Exception as e: report["feeds"][mode]={"error":type(e).__name__}
    report["caveat"]="Exact identifiers only; snapshots not simultaneous; absence does not prove operational failure."
    print(json.dumps(report,indent=2))
if __name__=="__main__": main()
