# Operational pilot execution — one host, no Vercel rebuild per sample

## Decision
Use a single explicitly authorized persistent Linux host for the collector and a dedicated read-only FastAPI process. This is the lowest-complexity pilot: SQLite WAL on local disk, no shared network filesystem, no database exposure. Use an existing authorized host first; no paid resources provisioned. A Vercel function is not a persistent minute worker. Do not run the pilot from a company machine without permission.

The current hosted product and its historical assets remain unchanged until the complete release gate. The GTFS RT alternative is separate from ITS. Geometry fallback is shadow-only.

## Prerequisites
- A host that stays online for the agreed 24h, sufficient free disk and memory measured with the runtime smoke. Dedicated private user, writable data directory, TLS reverse proxy only if remote API access is needed.
- Review source terms, request budget, retention (default 7 days), and permitted use. No automated polling before that gate.
- Checkout a reviewed main SHA; Python 3.12; create a virtual environment and install apps/api/requirements.txt. Install a reviewed ASGI server (uvicorn) in this host environment separately.
- Configure a strong stable random vehicle HMAC key and a separate read token through a private environment file (0600). Do not print or commit keys, DB, checkpoints or backups.
- Download the official schedule once, validate the ZIP with the existing loader, record SHA-256; immutable schedule per database. Do not silently update on each poll.

## Start
From apps/api, using a private path and environment set by the host administrator:

```sh
PYTHONPATH=. python scripts/collect_gtfs_operational.py --db /persistent/gtfs-bus.sqlite --gtfs /persistent/gtfs.zip --once
PYTHONPATH=. python scripts/collect_gtfs_operational.py --db /persistent/gtfs-bus.sqlite --gtfs /persistent/gtfs.zip --incremental --interval 60
```

Use a service supervisor under the dedicated account after the one-shot run succeeds. Only one writer; no parallel ITS process sharing the DB. Set MOBILITY_OPERATIONAL_DB to the existing file and MOBILITY_PILOT_READ_TOKEN to the private secret in a separate read-service environment; do not set MOBILITY_PILOT_READ_URL on that host. Run the dedicated `pilot_read_app:app` bound to localhost via an ASGI server. The reverse proxy, if authorized, exposes only TLS and the three aggregate read endpoints plus the sanitized recent-positions endpoint. Verify token rejection and that docs are disabled. Never expose SQLite or a raw observation endpoint.

## Acceptance
- Short smoke: actual official feed, bounded receipt cutoff, durable backup restore, incremental advancement and token-protected HTTP contract. GitHub workflow uses a temporary private DB, never uploads it.
- Real 24h: record start/end and source failures; run scripts/audit_operational_pilot.py against the actual private DB, review missing minutes, resource usage, upstream cadence, restart recovery and field validation. Do not interpret a single successful sample as uptime.
- External bridge: configure MOBILITY_PILOT_READ_URL and MOBILITY_PILOT_UPSTREAM_TOKEN only in the server-side Vercel API after authorized TLS is available. Then verify all three web BFF routes, historical case 301 and fail-closed behavior. One consolidated release after exact-SHA CI; no force builds.
- On rollback or host outage: retain historical demo, report pilot unavailable/stale, never substitute zeros or mark all vehicles absent. Preserve data only within retention policy.

## Continuous operation checklist (RT07–08)

The following unit templates are examples, not enabled services. Adapt the paths and user/group to an explicitly authorized Linux host. Use a dedicated user, private data path and separate 0600 environment files; the worker lock is per canonical database path, not a distributed lock. Start with one worker and one read process. Verify the clock is synchronized, free disk, logs, backup/restore, restart, stale/unavailable behavior and unauthorized request rejection. Do not expose the ASGI port directly or create an unauthenticated tunnel. No automatic systemd enable/start is performed by CI.

- Worker: `deploy/pilot/rio-gtfs-worker.service`; prepare the pinned schedule and DB, then run one explicit --once sample before supervised operation.
- Read service: `deploy/pilot/rio-gtfs-read.service`; configure a strong separate token, local TLS reverse proxy, and server-side bridge credentials. Never share a token in frontend code.
- `/v1/sources/recent-positions` is a bounded latest receipt, not a public raw telemetry endpoint. A 180s cutoff is a pilot design choice. Unmatched exact trip context is excluded by line/direction filters. UI explicitly switches away from historical evidence and reads the collector's materialization only.
- Observe a real 24-hour period before claiming continuous operation. Use the existing audit script, verify no excessive upstream requests, compare receipt freshness, confirm source terms, and review capacity. Publishing the map code does not activate collection.
