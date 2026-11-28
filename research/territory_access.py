import json, urllib.request, time
def get(url, cap=32*1024*1024):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"mobi-1565-research/0.3"}),timeout=25) as r:b=r.read(cap+1)
    if len(b)>cap:raise ValueError("size limit")
    return b
def emit(p):print(json.dumps(p,ensure_ascii=False,indent=2))

import csv,io,zipfile
from collections import defaultdict
from urllib.parse import urlencode
from scipy.spatial import cKDTree
CENSUS="https://pgeo3.rio.rj.gov.br/arcgis/rest/services/Hosted/Mapa_Rio_Camada_Censo_Demogr%C3%A1fico_Setores/FeatureServer/0/query"
def query(params):return json.loads(get(CENSUS+"?"+urlencode({"f":"json",**params})))
def xy(lat,lon):return (lon*102000,lat*111195)
def assess(rows,points):
    tree=cKDTree(points);pop=covered=0;seen=set();by=defaultdict(lambda:[0,0]);missing=0
    for r in rows:
        a=r["attributes"];g=r.get("centroid") or r.get("geometry") or {};p=a.get("total_de_p");ident=a.get("fid")
        if ident in seen:continue
        seen.add(ident)
        if not isinstance(p,(int,float)) or p<0 or "x" not in g or "y" not in g:missing+=1;continue
        d,_=tree.query(xy(g["y"],g["x"]));pop+=p;b=by[str(a.get("bairro"))];b[0]+=p
        if d<=500:covered+=p;b[1]+=p
    return {"sectors":len(seen),"missing":missing,"sample_population":pop,"within_500m_centroid_population":covered,"neighborhoods":[{"name":k,"population":v[0],"within":v[1]} for k,v in sorted(by.items(),key=lambda x:x[1][0],reverse=True)[:10]]}
def main():
    count=query({"where":"1=1","returnCountOnly":"true"})["count"];rows=[]
    for offset in range(0,min(count,1000),200):
        p=query({"where":"1=1","outFields":"fid,bairro,total_de_p","returnGeometry":"true","returnCentroid":"true","outSR":"4326","resultOffset":offset,"resultRecordCount":200,"orderByFields":"fid"})
        if "error" in p:raise ValueError("census query failed")
        rows.extend(p["features"]);time.sleep(.4)
    with zipfile.ZipFile(io.BytesIO(get("https://dados.mobilidade.rio/gtfs/schedule"))) as z:
        points=[xy(float(r["stop_lat"]),float(r["stop_lon"])) for r in csv.DictReader(io.TextIOWrapper(z.open("stops.txt"),encoding="utf-8-sig")) if r.get("stop_lat") and r.get("stop_lon")]
    emit({"catalog_sector_count":count,"stop_points":len(points),"sample":assess(rows,points),"caveat":"First 1000 ordered sectors, not representative; centroid straight-line proximity only, no walking network, frequency or whole-sector coverage."})
if __name__=="__main__":main()
