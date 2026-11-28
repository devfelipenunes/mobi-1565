"""One live read of each official source; aggregate evidence only."""
import json
from datetime import datetime,timezone
from mobility.operational_gtfs import download,RT_URL,SCHEDULE_URL,trip_index,normalize
def run():
    body=download(SCHEDULE_URL,32*1024*1024)
    trips,digest=trip_index(body)
    raw=download(RT_URL,16*1024*1024)
    rows,counts=normalize(raw,trips,b"ephemeral-probe-key-not-persisted"*2,datetime.now(timezone.utc))
    return {"source":"gtfs.bus","gtfs_sha256":digest,"indexed_trips":len(trips),"unique_records":len(rows),
            **counts,"coverage_verified":False,"identity_crosswalk_verified":False}
if __name__=="__main__":print(json.dumps(run()))
