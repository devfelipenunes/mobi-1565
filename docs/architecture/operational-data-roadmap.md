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
| R08 failure recovery | Bounded pages, status reporting; retries/backfill and rate policy pending |
| R09 infrastructure | SQLite shared-volume pilot; external production store and cost review pending |
| R10 persistence | Local SQLite pilot, no production credentials configured |
| R11 snapshot migration | Pending; preserve audited historical bundle until parity |
| R12 retention | Pilot configurable 1–30 days; backups and restoration pending |
| R13 incremental analytics | Pending: match shape and stop passages causally before headways |
| R14 indicators | Pending: no operational alerts inferred from sample |
| R15 materialization | Pending: external snapshot manifests and atomic publication |
| R16 parity | Pending: replay with existing historical reference |
| R17 API | Read-only freshness route; full current/history contracts pending |
| R18 frontend | Freshness BFF and Quality panel implemented; production integration and operational metrics pending |
| R19 observability | Pilot attempt/age reporting; monitoring and alerts pending |
| R20 acceptance | Pending 24h run, regression suite, cost, recovery and coverage checks |

Never advertise realtime detection or zero fleet from empty, pending or incomplete feeds. No production changes or live scheduler are enabled by this PR.
