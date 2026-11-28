"""One official feed sample, actual receipt cutoff, local durable restore and HTTP contract.
No raw identifiers, positions, DB, token or checkpoint are uploaded/logged.
"""
import json,os,secrets,time,tempfile,resource
from pathlib import Path
from datetime import datetime,timezone,timedelta
from unittest.mock import patch
from fastapi.testclient import TestClient
from mobility.operational_gtfs import download,RT_URL,SCHEDULE_URL,trip_index,collect
from mobility.operational_ingest import open_store,bind_source,bind_schedule,minute_of
from mobility.operational_metrics import geometry,latest
from mobility.operational_checkpoint import advance
from scripts.backup_operational import backup
from pilot_read_app import app

def clock():return datetime.now(timezone.utc)

def run():
    started=time.monotonic()
    schedule=download(SCHEDULE_URL,32*1024*1024)
    trips,sha=trip_index(schedule)
    shapes,meta,shape_sha=geometry(schedule)
    assert sha==shape_sha and shapes and trips
    raw=download(RT_URL,16*1024*1024)
    received=clock()
    token=secrets.token_urlsafe(48)
    with tempfile.TemporaryDirectory(prefix="rio-pilot-") as root:
        path=Path(root)/"pilot.sqlite";restored=Path(root)/"restored.sqlite"
        db=open_store(path)
        try:
            bind_source(db,"gtfs.bus");bind_schedule(db,sha)
            result=collect(db,raw,trips,secrets.token_bytes(32),received)
            if not result["unique_records"]:raise RuntimeError("empty public feed")
            initial=advance(db,"bus",minute_of(received),shapes,meta,sha)
            eligible=0
            for (payload,) in db.execute("SELECT payload FROM observations"):
                r=json.loads(payload);m=meta.get(r["shape_id"])
                if m and r["route_id"]==m[0] and r["direction_id"]==m[1] and r["line"] and (not m[3] or r["line"]==m[3]):
                    eligible+=1
            assert initial["received_observations"]==0
        finally:db.close()
        backup(path,restored)
        cutoff=minute_of(received)+timedelta(minutes=1)
        # Wait only until the real receipt minute closes; never fabricate future availability.
        time.sleep(max(0,(cutoff-clock()).total_seconds()+0.1))
        db=open_store(restored)
        try:
            result2=advance(db,"bus",cutoff,shapes,meta,sha)
            assert result2["received_observations"]==result["unique_records"]
            assert advance(db,"bus",cutoff,shapes,meta,sha)==result2
            assert latest(db,"bus")["gtfs_sha256"]==sha
        finally:db.close()
        with patch.dict(os.environ,{"MOBILITY_OPERATIONAL_DB":str(restored),"MOBILITY_PILOT_READ_TOKEN":token,"MOBILITY_PILOT_READ_URL":"","MOBILITY_PILOT_UPSTREAM_TOKEN":""}):
            with TestClient(app) as client:
                assert client.get("/v1/sources/freshness").status_code==401
                assert client.get("/v1/sources/recent-positions").status_code==401
                h={"Authorization":"Bearer "+token}
                fresh=client.get("/v1/sources/freshness",headers=h)
                metrics=client.get("/v1/sources/pilot-metrics",headers=h)
                summary=client.get("/v1/sources/collection-summary?minutes=5",headers=h)
                recent=client.get("/v1/sources/recent-positions",headers=h)
                assert fresh.status_code==metrics.status_code==summary.status_code==recent.status_code==200
                frame=recent.json()
                assert frame["source"]=="gtfs.bus" and frame["coverage_verified"] is False
                assert frame["state"] in ("recent","no_recent_observations")
                assert "vehicle_token" not in recent.text and all(set(p)=={"id","latitude","longitude","observed_at","line","direction"} for p in frame["points"])
                if frame["state"]=="recent":
                    assert frame["total"]==len(frame["points"]) and 0<frame["total"]<=result["unique_records"]
                else:assert frame["total"] is None and not frame["points"]
                assert fresh.json()["source"]==metrics.json()["source"]=="gtfs.bus"
                assert metrics.json()["coverage_verified"] is False
                assert "vehicle_token" not in metrics.text
                assert client.get("/docs",headers=h).status_code==404
        return {"source":"gtfs.bus","received_at":received.isoformat(),"cutoff":cutoff.isoformat(),
            "gtfs_sha256":sha,"indexed_trips":len(trips),"eligible_shapes":len(shapes),
            "unique_observations":result["unique_records"],"exact_trip_matches":result.get("matched_trip",0),
            "geometry_context_eligible":eligible,"processed_observations":result2["received_observations"],
            "database_bytes":restored.stat().st_size,"peak_rss_mib":round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,2),
            "duration_s":round(time.monotonic()-started,2),"backup_restore":True,"idempotent_restart":True,
            "authenticated_aggregate_routes":3,"authenticated_recent_positions_route":True,"recent_state":frame["state"],"recent_points":frame["total"],"recent_exact_context":frame["matched_total"],"unauthorized_rejected":True,
            "coverage_verified":False,"24h_validated":False,
            "limitations":"One real sample, no continuous service, no independent stop-arrival accuracy."}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True))
