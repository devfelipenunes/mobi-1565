"""Offline, bounded HTTP baseline. No upstream calls or deployment claims."""
import json
import resource
import statistics
import time
from fastapi.testclient import TestClient
from main import app

PATHS = (
    "/health",
    "/v1/operations/investigations",
    "/v1/operations/investigations/rankings?limit=25",
    "/v1/operations/episode-guidance?id=2ff8d9e21d68f93d0f3d9898",
    "/v1/operations/display/network?line=301",
    "/v1/operations/display/positions?frame=0&line=301",
    "/v1/operations/display/minute-positions?frame=0&line=301",
    "/v1/operations/display/minute-positions?frame=89",
    "/ready",
)

def measure(client, path):
    def once():
        start = time.perf_counter()
        response = client.get(path)
        elapsed = (time.perf_counter() - start) * 1000
        response.raise_for_status()
        return elapsed, len(response.content)
    first, size = once()
    warm = [once() for _ in range(5)]
    return {"path": path, "first_ms": round(first, 2),
            "warm_median_ms": round(statistics.median(x[0] for x in warm), 2),
            "warm_max_ms": round(max(x[0] for x in warm), 2),
            "response_bytes": size}

if __name__ == "__main__":
    with TestClient(app) as client:
        results = [measure(client, path) for path in PATHS]
    print(json.dumps({"scope": "offline_testclient_sequential_shared_process",
                      "peak_rss_kib_linux": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                      "results": results}, indent=2))
