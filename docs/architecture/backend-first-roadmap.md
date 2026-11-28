# Backend-first integration R01–R12
Base: babda2d8da54d0a1249e1db8462404aad1bdce94. Scope: historical CCO, no new data sources or production deploy.
| Round | Delivery / remaining evidence |
|---|---|
| R01 | Route inventory: main.py includes query, network, static, operations, geometry, replay, intelligence, display; 30 GET routes including health/version. |
| R02 | Overview BFF and global catalog metrics, overlapping counts separate. |
| R03 | Candidate detail BFF and snapshot-bound evidence export. |
| R04 | Episode detail BFF and snapshot-bound evidence export. |
| R05 | Existing map layers already include GTFS, filtered evidence, historical GPS and stop drilldown; individual geometry BFF now powers an on-demand candidate stop map with snapshot and stop-ID checks. |
| R06 | Optional map synchronized to replay clock, 90 minute frames / 18 geography frames; no future frame or interpolation. |
| R07 | Line comparison with rate meter, existing filters and profile. |
| R08 | Existing official consortium summary and detail enhanced with totals and filter-specific attendance meter; no new finance metrics. |
| R09 | Daily nominal rate meters; territory cohort table enhanced with recurrence meters. |
| R10 | Source catalog and API version, explicitly not a live health check. |
| R11 | Scope candidate fetch to Operation, use shared effect helper in selected existing panels. Further profiling and payload reduction pending. |
| R12 | Add unit tests for response contracts, identity and replay time; CI, hosted smoke and visual regression required before merge. |
Conditional routes /v1/network/stops and /shapes need MOBILITY_GTFS_PATH; /v1/vehicles/sample and /bicycles/sample require live-sample flag. Do not enable in this release. No live fleet, notification, sanctions, demand or impact claims. Review remains local. |

## Integration checkpoint
Prior branch CI: Web foundation 46174130647 (build), Web runtime tests 46174130686 (bridge, build, E2E), both passed. Main advanced with analytics, operational detail and drilldown; preserve all new panels and routes in integration. Explicit CDN cache for validated static display responses (5 min); errors remain no-store. Network response size and cold-start performance still require measurement. Re-run CI on combined head before merge.

## Frozen closure R13–R20 — no R21
R13 collapse duplicate/contextual overview; primary operational view stays focused. R14 load full network only on explicit request, retain validated filtered map and CDN cache. R15 shared historical scope on operation/indicators/catalog, initial line/sense on network and initial line on replay; replay is fixed on 21 November, official August data is independent. R16 exact related-long candidate drilldown from short-case, snapshot-bound. R17 request-keyed loading prevents stale analytics and drilldown content. R18 responsive shared scope form and context disclosure. R19 baseline external sample: backend health 990 ms, analytics overview 825 ms, recurrence 981 ms, territorial 1185 ms, full network 2102 ms and extraction capped at 1M characters. These are not controlled benchmarks. R20 CI + merge + deployed SHA + functional smoke. No new sources, live GPS, sanctions, financial estimates, auth/persistence, external notices, or additional rounds. Release criteria: passing build/bridge/E2E, no loss of existing operational capabilities, exact evidence snapshot and scope, no automatic full-network payload on unfiltered Operation, no scope leakage, deployed commit smoke. If a criterion fails, fix within the corresponding round; no scope expansion.
