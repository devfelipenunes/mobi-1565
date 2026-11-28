"""Bounded in-process concurrency check; no traffic to public APIs."""
from concurrent.futures import ThreadPoolExecutor
import json
import math
import resource
import statistics
import time
from fastapi.testclient import TestClient
from main import app

CASES = (
    ("/health", "status", "ok"),
    ("/v1/operations/investigations", "observations", 4274),
    ("/v1/operations/investigations/episodes/2ff8d9e21d68f93d0f3d9898/observations?limit=100", "total", 50),
    ("/v1/operations/episode-guidance?id=2ff8d9e21d68f93d0f3d9898", "conclusion", "human_review_required"),
    ("/v1/operations/display/minute-positions?frame=0&line=301", "frame", 0),
    ("/v1/operations/display/minute-positions?frame=89", "frame", 89),
    ("/ready", "status", "ready"),
)

def run(client, workers):
    def once(case):
        path, key, expected = case
        t = time.perf_counter()
        r = client.get(path)
        elapsed = (time.perf_counter()-t)*1000
        r.raise_for_status()
        if r.json().get(key) != expected:
            raise AssertionError("response mismatch: " + path)
        return elapsed, r.headers["x-request-id"], len(r.content)
    jobs = CASES * 8
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(once, jobs))
    duration = time.perf_counter()-start
    latencies = sorted(r[0] for r in results)
    if len({r[1] for r in results}) != len(jobs):
        raise AssertionError("duplicate request IDs")
    return {"workers": workers, "requests": len(jobs), "successful": len(results),
            "wall_seconds": round(duration, 3), "requests_per_second": round(len(jobs)/duration, 2),
            "median_ms": round(statistics.median(latencies), 2),
            "p95_ms": round(latencies[math.ceil(.95*len(latencies))-1], 2),
            "max_ms": round(max(latencies), 2), "response_bytes": sum(r[2] for r in results)}

if __name__ == "__main__":
    with TestClient(app) as client:
        # Warm the immutable assets; mixed segments still exercise the bounded cache.
        client.get("/ready").raise_for_status()
        results = [run(client, n) for n in (4, 8)]
    print(json.dumps({"scope": "offline_shared_process_mixed_requests",
                      "peak_rss_kib_linux": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                      "results": results}, indent=2))
