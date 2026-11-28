# Cycle 3 — measured evidence, 28 November 2026

All eight fronts pursued in independent PRs. No product or track selected. The data below are initial experiment results, not production validation.

| PR | Evidence | Limitation |
|---|---|---|
| [#7](https://github.com/devfelipenunes/mobi-1565/pull/7) | 18/21 responses useful; weather 0/3; bus GTFS-RT median 334 ms, BRT 210 ms, GBFS 1214 ms | Three rounds, no SLA |
| [#8](https://github.com/devfelipenunes/mobi-1565/pull/8) | 5,581 records across six providers; Conecta Sistema Rio 1,000/1,000 shapes and HDOP; Zirix 17/1,000 shapes and no trip IDs | Bounded first-page samples, not provider-wide quality |
| [#9](https://github.com/devfelipenunes/mobi-1565/pull/9) | 300 RT entities: 71 exact trip IDs, 211 geometry candidates, 14 outside threshold, 4 no candidate | Geometry candidates not verified against ground truth; no accuracy claim |
| [#10](https://github.com/devfelipenunes/mobi-1565/pull/10) | 80 bicycles transferred in each simulation; baseline 256.56 straight-line km vs nearest-pair 15.77; 16 vs 17 empty stations left | Weak alphabetical baseline, independent transfers, synthetic capacity/budget, no road matrix/depot/demand |
| [#11](https://github.com/devfelipenunes/mobi-1565/pull/11) | May 2025 aggregate ticketing file: 5 rows; month, mode/operator, fares, subsidy, transaction count. Metro workbook 99 rows/6 columns | No verified route/hour granularity; ticketing license unspecified |
| [#12](https://github.com/devfelipenunes/mobi-1565/pull/12) | 222,870 arrivals, 123,111 observed inter-vehicle intervals; 31,074 over 20 min, 11,619 under 2 min | Observed passages have selection bias; neither gap nor comboio automatically proven |
| [#13](https://github.com/devfelipenunes/mobi-1565/pull/13) | 13,782 census sectors in catalogue, 7,694 GTFS stop points, 1,000 sampled sectors; 383,841 population, 375,824 assigned to centroids within 500 m | Ordered sample not representative; Euclidean centroid proxy, not real accessibility or citywide coverage |
| [#14](https://github.com/devfelipenunes/mobi-1565/pull/14) | Incumbent review across ten hypotheses | No customer interviews or buyer validation |
| [#15](https://github.com/devfelipenunes/mobi-1565/pull/15) | Rubric and gates for all ten hypotheses | No actual jury scores |

## Candidate readiness (data evidence only; not a winner ranking)

- Stronger now: TransitFeed QA, FleetSignal, TransitReliability (distinct measurable problems with public data; incumbents strong). TransitAccess (sector data confirmed; walking graph/frequency still absent).
- Conditional: BikeBalance (real inventory, simulation; Lyft offers rebalancing already), BikeConnect (existing Moovit functionality), MobilityCost (aggregate resources, financial parsing still needed), FleetDisruption (OSRM but no authorized live incident feed).
- Material blocker: DemandGap (no validated line/hour demand); RainImpact (weather instability and no independent flood/closure evidence).

All require real user, deploy and agent task evidence. City track additionally requires ETA CSVs. No product is yet validated or selected.

Next: use strong distance-aware bicycle baseline and explicit objective tradeoffs; validate map-matching with held-out known trips; check station-level headway coverage and planned frequency; extend census to all sectors and use walk network; inspect more aggregate demand resources. Shared unit CI initially failed on #11/#13 for missing dependencies; fixes pushed, latest CI must pass before merge.
