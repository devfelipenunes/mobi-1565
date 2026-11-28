# Operational data roadmap — pilot checkpoint

## Evidence 2026-11-28
- ITS bus/BRT/VLT returned empty pages with provider status pending at 18:26 UTC. Not zero fleet or coverage.
- A second probe of closed minute 18:23 UTC returned HTTP 500 for all three ITS modes; a single probe cannot establish sustained source availability. Do not activate the pilot continuously until source behavior and terms are validated.
- Bike Rio GBFS station status and station information returned data. Status TTL observed: 18 seconds; not a guaranteed cadence.
- GPS SPPO URL /gps/sppo returned HTTP 404 without parameters; historical access and required parameters remain to be checked.
- ITS OpenAPI 0.2.1b0 documents a one-minute UTC receipt-time query, cursor max length 48, page limit up to 5000, and incomplete upstream historical retention. Query a closed minute, preserve provider and observation timestamps separately. Do not assume supplier status or coverage.
- Existing production health confirmed BFF-to-FastAPI; live sample was not confirmed.
- Existing storage persists only aggregate sample snapshots; CCO analytical assets are bundled Python modules; contract, financial and accessibility experimental routes use Next.js local references.

## Pilot
Run from apps/api on a dedicated persistent host:
```sh
export MOBILITY_VEHICLE_HMAC_KEY='<stable secret of at least 32 bytes>'
PYTHONPATH=. python scripts/collect_operational.py --db /persistent/mobility.sqlite --mode bus --once
```
Use an externally supervised process without --once for periodic collection, after source terms/rate budget approval. Configure MOBILITY_OPERATIONAL_DB to the same persistent volume for the FastAPI freshness route. Do not use Vercel's ephemeral filesystem for durable storage. SQLite is a single-host pilot decision, not a multi-instance production recommendation. Keep the key stable and private, never commit the DB or key. Pseudonymized tokens are not anonymous data; keep restricted access. No raw IDs returned by the public route. Default seven-day retention is a pilot assumption. No automatic provisioning or deployment.

## R01–R20 gates
| Gate | Status |
|---|---|
| R01 source inventory | Partial: ITS, GBFS, SPPO probe; GTFS and ArcGIS require follow-up |
| R02 availability/rate | Partial: point probes only; terms and sustained coverage unknown |
| R03 data contract | ITS schema reviewed; coverage and provider success semantics unverified |
| R04 dependencies | CCO historical assets, local prototype, aggregate-only ingest identified |
| R05 adapters | Pilot ITS bounded closed-minute pagination |
| R06 collector | Opt-in CLI loop; host and multi-mode scheduling pending |
| R07 dedup | Fingerprint and transactional inserts; late/cross-minute semantics to validate |
| R08 failure recovery | Bounded recent-minute recovery, persisted 429 cooldown, paced requests; source rate/coverage gates pending |
| R09 infrastructure | SQLite shared-volume pilot; external production store and cost review pending |
| R10 persistence | Local SQLite pilot, no production credentials configured |
| R11 snapshot migration | Optional content-addressed external files and exporter for investigation, geometry and display; deployment and new-version registry pending |
| R12 retention | Pilot configurable 1–30 days and integrity-checked backup command; restoration drill pending |
| R13 incremental analytics | Bounded rolling receipt replay using promoted research projection engine; durable checkpoint pilot now implemented; verified live GTFS and end-to-end parity pending |
| R14 indicators | Pilot estimated passages, observed intervals and prior-only candidate threshold; no confirmed incidents |
| R15 materialization | Atomic SQLite publication of pilot metrics; dynamic historical snapshot registry pending |
| R16 parity | Synthetic receipt prefix tests and existing historical asset parity; historical line 867 kernel parity workflow added; production-normalized parity and independent validation pending |
| R17 API | Freshness, collection summary and materialized pilot metrics; current fleet not asserted |
| R18 frontend | Freshness and bus pilot metrics in Quality panel; no production data configured |
| R19 observability | Pilot attempt/age reporting; monitoring and alerts pending |
| R20 acceptance | Auditable 24h acceptance report command; actual continuous run, production and independent verification pending |

Never advertise realtime detection or zero fleet from empty, pending or incomplete feeds. No production changes or live scheduler are enabled by this PR.

## Recovery / external historical assets
- Recovery defaults to one target minute per cycle; opt in to bounded recovery with --lookback 5 --budget 2. 429 causes persisted five-minute cooldown; requests paced at one second minimum in a single process. Never run parallel workers without shared rate control. These limits are pilot assumptions, not source authorization.
- The receipt timestamp records when our collector first accepted the observation. Legacy rows with unknown first receipt are excluded from point-in-time aggregates. Collection summary is telemetry counts only, not stop passages or fleet counts.
- Export with PYTHONPATH=. python scripts/export_historical_assets.py --directory /persistent/snapshots. Configure MOBILITY_SNAPSHOT_DIR only after all four files are exported. Configured external reads fail closed if corrupt/missing; unset to use the bundled assets. Hashes remain pinned to the audited release; dynamic version registry is not implemented.
- Back up via python scripts/backup_operational.py --db /persistent/mobility.sqlite --output /private-backups/mobility.sqlite. Backups contain pseudonymous observations: restrict access and enforce the same retention policy. 

## Analytics pilot
The promoted research kernel uses a fixed 30-second event watermark, 90-second crossing gap, 60m projection radius, no final flush. It reads a bounded one-hour receipt window, not an unbounded stream; only unambiguous GTFS route/direction/stop sequences qualify. The threshold is descriptive (at least 3 previous intervals, 2x prior median and >=20 minutes), not nominal or contractual. No public raw IDs. Configure --gtfs on the worker or run scripts/materialize_operational.py --db ... --gtfs ... separately. New metrics are stored atomically with a digest; GTFS hash is published. No claims of live coverage or independent arrival accuracy. The first pilot is restricted to bus product use; no automatic deployment.

## Deployment boundary and acceptance
The SQLite pilot requires one persistent worker/API host with restricted volume access. Vercel cannot share this SQLite volume with a remote collector; an optional authenticated HTTPS read bridge is now implemented; PostgreSQL remains an alternative. Evaluate cost/limits before provisioning. No provider account/credential has been configured. Preserve existing Vercel historical demo. Pilot defaults to 30-minute rolling recomputation; opt-in --incremental uses an atomic SQLite checkpoint and bounded per-minute aggregate store. Do not switch writers on a running database without an explicit transition. Run PYTHONPATH=. python scripts/audit_operational_pilot.py --db /persistent/mobility.sqlite --hours 24 after an actual run; an empty day is explicitly not acceptance. UI only displays aggregate pilot metrics and provenance; it does not replace historical operational indicators.

Historical parity workflow compares each receipt bucket against the existing research Engine and restarts at minute 30; it evaluates against the GPS-derived arrivals for line 867. This verifies kernel reuse, not end-to-end operational accuracy. The trusted offline GTFS loader allows the research archive's 768 MiB decompressed ceiling; evaluate memory on the actual host before activation.

## Follow-up source probes and read bridge
- ITS /healthz returned ok, /readyz HTTP 503. Legacy GPS SPPO returned 404 even with a one-minute dataInicial/dataFinal query. GTFS Realtime bus returned binary content; decoded coverage not yet validated. GTFS schedule exceeded the browser extraction size limit, not proof of source failure. Single bounded decoder probe available: PYTHONPATH=. python scripts/probe_gtfs_realtime.py. Do not merge ITS and GTFS observations before a validated identity/route/shape crosswalk.
- Host the pilot worker and read API on a persistent trusted host; set MOBILITY_OPERATIONAL_DB and a strong secret MOBILITY_PILOT_READ_TOKEN there. In the Vercel API only, configure MOBILITY_PILOT_READ_URL to that host's HTTPS base and MOBILITY_PILOT_UPSTREAM_TOKEN to the matching secret. No public URL parameters or redirects are accepted; only three bounded aggregate read routes are proxied. Keep the upstream credential server-side. The hosted pilot must not configure the bridge to itself. No host or secret has been provisioned; this is an implementation, not a deployment.
- Vercel Hobby cron is not an appropriate minute-level worker (https://vercel.com/docs/cron-jobs/usage-and-pricing). Keep the collection loop independent of deployment; a persistent host is an explicit infrastructure gate.

## Durable incremental pilot
Run with --gtfs and --incremental on a single persistent worker. Checkpoint, per-minute output and public materialization commit in one SQLite transaction. State is private, digest-checked, tied to GTFS hash, bounded and refuses gaps over one hour. First start processes five minutes of warm-up; no coverage claim. Changing GTFS or recovering a long interruption requires a new pilot database or explicit recovery procedure, not a silent reset. Synthetic restart/idempotency tests and bounded binary GTFS decoder probe added. Retention for checkpoints relies on restricted pilot database lifecycle; do not archive private state indefinitely.

## GTFS RT isolated worker
GTFS RT bus uses its own SQLite database, bound to source gtfs.bus; ITS writer refuses it. Exact trip_id with matching route_id and non-conflicting direction is required; unmatched positions remain telemetry without shape/line, never inferred crossings. The collector is opt-in: PYTHONPATH=. python scripts/collect_gtfs_operational.py --db /persistent/gtfs-bus.sqlite --gtfs /persistent/gtfs.zip --once. Add --incremental only after association and geometry coverage are measured. Polling at >=60s, 429 cooldown, pseudonymization, no public raw IDs. The worker uses a pinned schedule file, not automatic schedule refresh; no cross-source fusion. A one-shot CI probe measures exact-trip association with the current public schedule. No host provisioned.

GTFS source and schedule hash are locked to the pilot database. A schedule change requires a new database, preventing mixed interpretations of earlier observations. The rate-limit cooldown survives worker restart; analytical failure is not mislabeled as source failure. Source label is exposed to the quality panel. No automatic source switching, no mixed-fleet counts.
