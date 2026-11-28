"""Opt-in integration evidence. Only counts/status; no position data in logs."""
import json,os,tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from main import app
from scripts.live_adapters import binary

def run():
    report={}
    os.environ["MOBILITY_LIVE_SAMPLE_ENABLED"]="1"
    with tempfile.TemporaryDirectory() as tmp,TestClient(app) as c:
        try:
            path=Path(tmp)/"schedule.zip"
            path.write_bytes(binary("https://dados.mobilidade.rio/gtfs/schedule",32*1024*1024))
            os.environ["MOBILITY_GTFS_PATH"]=str(path)
        except Exception as exc: report["schedule_download"]={"error":type(exc).__name__}
        endpoints=["/v1/sources","/v1/vehicles/sample?mode=bus","/v1/vehicles/sample?mode=brt","/v1/vehicles/sample?mode=tram","/v1/bicycles/sample?limit=5","/v1/network/stops?limit=5","/v1/network/lines?limit=5"]
        for route in endpoints:
            try:
                r=c.get(route);b=r.json()
                report[route]={"status":r.status_code,"state":b.get("state"),"count":len(b.get("items",b.get("features",b.get("sources",[]))))}
            except Exception as exc:report[route]={"error":type(exc).__name__}
        if report.get("/v1/network/lines?limit=5",{}).get("count",0):
            rid=c.get("/v1/network/lines?limit=1").json()["items"][0]["id"]
            try:
                r=c.get("/v1/network/shapes",params={"route_id":rid})
                report["shapes"]={"status":r.status_code,"count":len(r.json().get("features",[]))}
            except Exception as exc:report["shapes"]={"error":type(exc).__name__}
    print(json.dumps(report,indent=2))
if __name__=="__main__":run()
