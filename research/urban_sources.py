import json
import urllib.request
def get(url, max_bytes=32*1024*1024):
    req=urllib.request.Request(url, headers={"User-Agent":"mobi-1565-research/0.2"})
    with urllib.request.urlopen(req, timeout=25) as r:
        body=r.read(max_bytes+1)
    if len(body)>max_bytes: raise ValueError("size limit")
    return body

import time
SOURCES={
 "ibge_rio_municipality":"https://servicodados.ibge.gov.br/api/v1/localidades/municipios/3304557",
 "ibge_population":"https://servicodados.ibge.gov.br/api/v3/agregados/4714/periodos/2022/variaveis/93?localidades=N6%5B3304557%5D",
 "gis_transport_layers":"https://pgeo3.rio.rj.gov.br/arcgis/rest/services/Transporte_Trafego/Transporte_publico/FeatureServer?f=json",
 "gis_transport_catalog":"https://pgeo3.rio.rj.gov.br/arcgis/rest/services/Transporte_Trafego?f=json",
 "ckan_setram":"https://dadosabertos.rj.gov.br/api/3/action/package_search?fq=organization%3Asetram&rows=10",
 "ckan_passageiros":"https://dadosabertos.rj.gov.br/api/3/action/package_search?q=passageiros&rows=10",
 "gbfs_regions":"https://riodejaneiro.publicbikesystem.net/customer/gbfs/v3.0/system_regions",
 "gbfs_geofence":"https://riodejaneiro.publicbikesystem.net/customer/gbfs/v3.0/geofencing_zones",
 "weather_hourly":"https://api.open-meteo.com/v1/forecast?latitude=-22.91&longitude=-43.20&hourly=precipitation&forecast_days=1"
}
def summarize(p):
    if isinstance(p,list): return {"items":len(p),"first_keys":sorted(p[0]) if p and isinstance(p[0],dict) else []}
    if "error" in p or p.get("success") is False: raise ValueError("API error")
    result={"keys":sorted(p)}
    if "layers" in p: result["layers"]=[{"id":x["id"],"name":x["name"]} for x in p["layers"]]
    if "services" in p: result["services"]=[{"name":x["name"],"type":x["type"]} for x in p["services"]]
    if p.get("success") is True:
        result["count"]=p["result"]["count"];result["datasets"]=[{"name":x["name"],"title":x["title"],"formats":sorted({r.get("format","") for r in x.get("resources",[])})} for x in p["result"]["results"]]
    if "data" in p: result["data_keys"]=sorted(p["data"])
    if "hourly" in p: result["hourly_keys"]=sorted(p["hourly"]);result["hours"]=len(p["hourly"].get("time",[]))
    return result
def main():
    report={}
    for name,url in SOURCES.items():
        try: report[name]={"url":url,**summarize(json.loads(get(url)))}
        except Exception as e: report[name]={"url":url,"error":type(e).__name__}
        time.sleep(.35)
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
