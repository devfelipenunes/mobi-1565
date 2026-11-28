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
