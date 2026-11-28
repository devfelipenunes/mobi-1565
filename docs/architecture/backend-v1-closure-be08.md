# BE08 — bounded backend V1 closure

Base 722869bd1da995d9717659f18f36fa255897ab35. No new sources, product features, visual changes, polling or forced deployments.

- BE08.02: minute resolution and explicit five-minute fallback already merged in base; hosted verification still required.
- BE08.03: readiness verifies all five bundled minute segments once per successful process lifetime; failures retry, return sanitized 503 and do not disable legacy positions.
- BE08.04: contracts: /v1/operations/display/minute-positions accepts frame 0–89 and optional line; returns historical_only, frame_count=90, resolution_minutes=1, available_at, day, line, total, points, source_run and snapshot_sha256 (segment hash). /ready checks minute_positions alongside the previous seven checks. /health remains liveness only.
- BE08.05: HTTP smoke checks first/last minute frames, line scope and invalid frame; existing parity and BFF tests remain.
- BE08.06: bounded TestClient baseline in existing API HTTP smoke workflow. First request is per route in a shared process, not independent cold-start; median/max of five repeat requests, response bytes and Linux peak RSS. Observational baseline, no fabricated SLO or network latency.
- BE08.07: readiness failure/retry/legacy availability test; existing source disabled and operational tests retained.
- BE08.01/08/10: exact-SHA CI, one consolidated hosted smoke, integrated E2E and release verification pending.
- BE08.09: separate authorized persistent host, source-policy and 24-hour acceptance required; no claim of continuous operation.

Concurrent FB01–FB08 integration: BFF accepts the exact legacy seven checks or the new eighth minute_positions check, rejects unknown checks, and shows absent minute validation as not verified. Added regression coverage for both versions.
First offline baseline (run 46182580942, PR head 777bca5c5f9da674289a5b532c01077f3c3739b8): 112 tests passed; peak RSS 136484 KiB; median warm route times 2.44–47.75 ms. Full frame 208096 bytes, filtered minute frame 1134 bytes. Shared-process measurements, not Vercel latency.
