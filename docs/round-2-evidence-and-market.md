# Round 2 — evidence and product criticism

No project or track selected. Findings are samples, not an SLA or validated market demand.

## Evidence from CI

- [Telemetry run](https://github.com/devfelipenunes/mobi-1565/actions/runs/46152709164): 3,612 rows, first pages only across 3 modes and 3 minutes; Conecta 838 rows, 814 shape IDs, lag median 12 s / p95 138 s; Maxtrack 91 rows, 61 shapes, 91 HDOP and satellite values, median 1 s / p95 2 s; Zirix 571 rows, 7 shapes, no trip IDs, median 2 s / p95 29 s, 5 negative lags excluded. Sonda BRT 1,500 rows, no server timestamp or shape IDs; Jaé VLT 612 rows, no speed or shape IDs. All coordinate samples in numeric bounds, not necessarily geographically accurate. Conecta Sistema Rio status OK but no rows in sampled pages. Sampling/truncation bias and repeated vehicle timestamps apply.
- [GTFS run](https://github.com/devfelipenunes/mobi-1565/actions/runs/46152711894): 494 routes, 17,361 trip IDs, 961 shape IDs. Bus GTFS-RT 1,638 unique vehicles; 1,627 route ID matches, 682 trip ID matches. BRT 145 unique vehicles, 135 route and trip ID matches. Feed ages 10s and 28s. ITS samples empty; no conclusion about exact cross-feed vehicle overlap. Fix in PR #4 retries recent minutes; revalidation pending.
- [GBFS run](https://github.com/devfelipenunes/mobi-1565/actions/runs/46152714858): 402/402 stations joined, 2,756 bikes and 4,038 docks available; 20 empty, 92 with <=2 bikes, 7 full, 37 with <=2 docks. Counts overlap; one snapshot only, not unmet demand.
- [Urban sources run](https://github.com/devfelipenunes/mobi-1565/actions/runs/46152717764): IBGE municipality and aggregate population payloads; ArcGIS 12 multimodal layers; 22 SETRAM datasets and 15 CKAN passenger search results. Hourly weather request URLError; prior current-weather probe passed.

## Newly discovered resources (metadata, not parsed files)

- [Bilhetagem eletrônica](https://dadosabertos.rj.gov.br/api/3/action/package_show?id=setram_sbe), [BUI](https://dadosabertos.rj.gov.br/api/3/action/package_show?id=setram_sbu), [gratuidades](https://dadosabertos.rj.gov.br/api/3/action/package_show?id=setram_sgr).
- [Rail passengers by month](https://dadosabertos.rj.gov.br/api/3/action/package_show?id=passageiros-transportados-por-mes-sistema-ferroviario), [metro passengers by month and line](https://dadosabertos.rj.gov.br/api/3/action/package_show?id=passageiros-transportados-por-mes-e-por-linha-sistema-metroviario-rj).
- [Elevator monthly availability](https://dadosabertos.rj.gov.br/api/3/action/package_show?id=indice-de-disponibilidade-mensal-dos-elevadores-do-sistema-ferroviario-rj), [escalator availability](https://dadosabertos.rj.gov.br/api/3/action/package_show?id=indice-de-disponibilidade-mensal-das-escadas-rolantes-do-sistema-ferroviario-rj).
- IBGE municipality-level population response is not census-sector geometry, still needed for TransitAccess.

## Competitive critique

| Hypothesis | Evidence / incumbent | Required differentiation test |
|---|---|---|
| TransitFeed QA | [MobilityData and GTFS validators](https://developers.google.com/transit/gtfs/guides/tools), [Swiftly data quality](https://www.goswift.ly/blog/tools-to-improve-transit-data) | Cross-provider diagnostic workflow with evidence beyond feed conformance |
| FleetSignal | [flespi telematics hub](https://flespi.com/telematics-hub) already normalizes multiple providers | Demonstrate transport-specific incident investigation that saves measurable analyst time; no physical diagnosis claims |
| TransitReliability | [Swiftly operations](https://www.goswift.ly/solution-operations) supports live operation and predictions | Distinct workflow with local evidence and frequency-based service; no generic dashboard |
| BikeBalance | [Dynamic rebalancing research](https://doi.org/10.1016/j.ejtl.2024.100147) already studies inventory predictions and reoptimization | Demonstrate feasible decisions with constraints and compare against a simple threshold baseline; no claim of novel algorithm or operator acceptance |
| FleetDisruption | [OptimoRoute fleet dispatch](https://optimoroute.com/fleet-dispatch/) already supports dynamic replanning | Handle documented city disruption and business priority constraints; need real user and authorized inputs |

These are competitor checks, not market validation. Other candidates require dedicated research. Rubric comparison must measure deliverable eligibility, real impact, agent tool-use and human review; no fictitious scores.

## Next experiments

1. GTFS exact-match rerun with recent-minute fallback; align timestamps and separate missing data from mismatch.
2. Probe supplier-specific samples instead of only first pages; calculate coverage and latency by provider, audit outliers.
3. Repeated GBFS snapshots (bounded), duration of empty/full stations and comparison against simple redistribution heuristic with clearly synthetic vehicle constraints.
4. Parse ticketing and accessibility files; check dates, geographic resolution, units and licenses.
5. Repeated endpoint availability/latency sample in PR #7; no load test.
