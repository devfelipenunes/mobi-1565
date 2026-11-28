"""Bounded, read-only discovery probes. No raw vehicle payloads persisted."""
import argparse
import io
import json
import time
import urllib.request
import urllib.error
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MAX_BYTES = 32 * 1024 * 1024

def utcnow():
    return datetime.now(timezone.utc).isoformat()

def summarize(kind, body):
    if kind == "zip":
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            names = {Path(n).name for n in archive.namelist()}
            required = {"stops.txt", "trips.txt", "routes.txt", "stop_times.txt"}
            if not required <= names:
                raise ValueError("missing GTFS tables")
            return {"state": "data", "tables": sorted(n for n in names if n.endswith(".txt"))}
    if kind == "protobuf":
        from google.transit import gtfs_realtime_pb2
        feed = gtfs_realtime_pb2.FeedMessage()
        feed.ParseFromString(body)
        if not feed.IsInitialized() or not feed.header.gtfs_realtime_version:
            raise ValueError("invalid GTFS-RT")
        count = sum(e.HasField("vehicle") for e in feed.entity)
        return {"state": "data" if count else "empty", "entities": len(feed.entity),
                "vehicles": count, "version": feed.header.gtfs_realtime_version,
                "timestamp": feed.header.timestamp}
    p = json.loads(body)
    if not isinstance(p, dict) or "error" in p:
        raise ValueError("unexpected JSON or API error")
    if kind == "its":
        records = p["data"]
        if not isinstance(records, list) or not isinstance(p["providers_status"], dict):
            raise ValueError("invalid ITS response")
        if any(not isinstance(r, dict) or not {"id_veiculo", "latitude", "longitude", "datetime"} <= r.keys() for r in records):
            raise ValueError("invalid vehicle record")
        keys = sorted({k for row in records for k in row})
        return {"state": "data" if records else "empty", "count": len(records),
                "fields": keys, "non_null": {k: sum(r.get(k) is not None and r.get(k) != "" for r in records) for k in keys},
                "minute": p["minuto_utc"], "providers": p["providers_status"],
                "has_next_page": bool(p.get("next_cursor"))}
    if kind == "stations":
        rows = p["data"]["stations"]
        if not isinstance(rows, list) or any(not isinstance(r, dict) or "station_id" not in r for r in rows):
            raise ValueError("invalid GBFS stations")
        ids = {str(r["station_id"]) for r in rows}
        return {"state": "data" if rows else "empty", "count": len(rows),
                "unique_stations": len(ids), "last_updated": p.get("last_updated"), "ttl": p.get("ttl")}
    if kind == "features":
        rows = p["features"]
        if not isinstance(rows, list):
            raise ValueError("invalid features")
        return {"state": "data" if rows else "empty", "count": len(rows)}
    if kind == "count":
        count = p["count"]
        if type(count) is not int or count < 0:
            raise ValueError("invalid count")
        return {"state": "data" if count else "empty", "count": count}
    if kind == "health":
        if p.get("status") not in {"ok", "ready"}:
            raise ValueError("unhealthy response")
        return {"state": "metadata", "status": p["status"]}
    if kind == "openapi":
        if not p.get("openapi") or not isinstance(p.get("paths"), dict):
            raise ValueError("invalid OpenAPI")
        return {"state": "metadata", "paths": sorted(p["paths"])}
    if kind == "ckan":
        if p.get("success") is not True:
            raise ValueError("CKAN unsuccessful")
        return {"state": "metadata", "catalog_count": p["result"]["count"]}
    if kind == "osrm":
        if p.get("code") != "Ok" or not p.get("routes"):
            raise ValueError("no route")
        route = p["routes"][0]
        return {"state": "data", "distance_m": route["distance"], "duration_s": route["duration"]}
    if kind == "weather":
        current = p["current"]
        return {"state": "data", "fields": sorted(current), "time": current.get("time")}
    raise ValueError("unknown probe kind")

def probe(spec, timeout):
    started = time.monotonic()
    result = {"id": spec["id"], "url": spec["url"], "checked_at": utcnow()}
    try:
        req = urllib.request.Request(spec["url"], headers={"User-Agent": "mobi-1565-research/0.1", "Accept": "*/*"})
        with urllib.request.urlopen(req, timeout=timeout) as response:
            result["http_status"] = response.status
            result["content_type"] = response.headers.get("Content-Type")
            body = response.read(MAX_BYTES + 1)
            result["bytes"] = len(body)
            if len(body) > MAX_BYTES:
                result["state"] = "size_limit"
            else:
                result.update(summarize(spec["kind"], body))
    except urllib.error.HTTPError as exc:
        result.update(http_status=exc.code, state="http_error")
        exc.close()
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        result.update(state="transport_error", error_type=type(exc).__name__)
    except Exception as exc:
        result.update(state="invalid_payload", error_type=type(exc).__name__)
    result["elapsed_ms"] = round((time.monotonic() - started) * 1000)
    return result

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", nargs="+", help="endpoint IDs")
    parser.add_argument("--timeout", type=int, default=12)
    parser.add_argument("--output", type=Path, default=Path("reports/api-probes.json"))
    args = parser.parse_args()
    specs = json.loads((ROOT / "endpoints.json").read_text(encoding="utf-8"))
    if args.only:
        unknown = set(args.only) - {s["id"] for s in specs}
        if unknown:
            parser.error("unknown endpoint IDs: " + ", ".join(sorted(unknown)))
        specs = [s for s in specs if s["id"] in args.only]
    results = []
    for spec in specs:
        result = probe(spec, args.timeout)
        results.append(result)
        print(json.dumps(result, ensure_ascii=False), flush=True)
        time.sleep(0.35)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"results": results}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
