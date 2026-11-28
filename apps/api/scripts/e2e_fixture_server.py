"""CI-only HTTPS fixture server: exercise actual adapters, no external requests."""
import argparse
from datetime import datetime,timezone
import uvicorn
from main import app
from mobility import query,network_routes

class FixtureReader:
    def read(self,url):
        if "station_information" in url:
            return {"data":{"stations":[{"station_id":"station-1","name":"Fixture","lat":-22.9,"lon":-43.2}]}}
        if "station_status" in url:
            return {"data":{"stations":[{"station_id":"station-1","num_vehicles_available":2,"num_docks_available":3,"last_reported":int(datetime.now(timezone.utc).timestamp())}]}}
        if "its.mobilidade.rio" in url:
            return {"providers_status":{"fixture":"ok"},"data":[{"id_veiculo":"fixture-1","latitude":-22.9,"longitude":-43.2,"datetime":datetime.now(timezone.utc).isoformat()}]}
        raise AssertionError("unexpected source")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--cert",required=True)
    parser.add_argument("--key",required=True)
    args=parser.parse_args()
    query.reader=FixtureReader()
    network_routes.reader=FixtureReader()
    uvicorn.run(app,host="127.0.0.1",port=8443,ssl_certfile=args.cert,ssl_keyfile=args.key)
