"""Single bounded, read-only binary source probe; no IDs in stdout."""
import json
from datetime import datetime,timezone
from urllib.request import Request,build_opener
from mobility.adapters.http import NoRedirect
from mobility.adapters.gtfs import vehicle_positions
from mobility.domain import Mode

def run():
    endpoint="https://dados.mobilidade.rio/gtfs/realtime/onibus/vehicle-positions"
    with build_opener(NoRedirect()).open(Request(endpoint,headers={"Accept":"application/x-protobuf","User-Agent":"mobi-1565/0.1"}),timeout=8) as r:
        body=r.read(16*1024*1024+1)
    now=datetime.now(timezone.utc)
    rows,skipped=vehicle_positions(body,Mode.BUS,"gtfs:bus",now)
    return {"source":"gtfs.bus","collected_at":now.isoformat(),"bytes":len(body),"valid_positions":len(rows),
      "skipped":skipped,"with_route":sum(x.route is not None for x in rows),
      "with_observed_at":sum(x.provenance.observed_at is not None for x in rows),"coverage_verified":False,
      "identity_crosswalk_verified":False,"not_merged_with_its":True}
if __name__=="__main__":print(json.dumps(run()))
