# Product discovery — no decision

Ten hypotheses, not a product roadmap. Official city track requires ETA CSVs and working deploy; open track requires named real user and central agent. Both use the same rubric (impact 30, agent 20, product 15, engineering 15, idea 10, presentation 10). No claim of customer validation.

| Candidate | Essential inputs | Agent action and output | Critical uncertainty | Potential buyer |
|---|---|---|---|---|
| TransitFeed QA | ITS + GTFS-RT + schedule | Compare matched vehicles, timestamp lag and coverage; produce reproducible discrepancy ticket | Common upstream, identity matching, existing validators | Integrators, app operators |
| FleetSignal | ITS telemetry + provider status | Investigate observation/send/receive lag, signal metrics, sequence gaps; recommend diagnostic action | Fields sparse across suppliers, no physical failure proof | Telematics vendors |
| TransitReliability | ITS + GTFS frequencies + historical arrivals | Reconstruct headways; prioritize recurrent irregularity and propose investigation | GPS coverage bias, no demand weighting | Transit operators |
| BikeBalance | GBFS status/info + road matrix | Identify station imbalance, solve transfer quantities and route, human approval | Actual demand and redistribution vehicle capacity/cost | Bike-share operators |
| BikeConnect | GBFS + GTFS + GIS + walking/cycling routes | Check bike pickup and return availability; compare feasible connections | Future availability, safe route and incumbent competition | Mobility apps, hotels |
| FleetDisruption | OSRM + customer jobs/vehicles + closure inputs | Replan feasible assignments under disruption; compare outcomes | No open verified live closure API; customer data absent | Service fleets |
| TransitAccess | GIS + GTFS + demographic data + walking graph | Simulate access improvements using catchments and frequency | Census join and real walking network not validated | Planning consultancies |
| DemandGap | ITS + GTFS + aggregated ticketing | Compare observed supply with demand by route/time; recommend review | Ticketing access not confirmed; GPS cannot infer occupancy | Public authorities |
| RainImpact | ITS + GIS rain zones + measured rain + incidents | Cross-check observed delays with weather; recommend investigation | Live rainfall and closure data missing; correlation not causation | Fleet operators |
| MobilityCost | CKAN resources + tariffs/demand/costs | Inspect records, reconcile units/time windows, compare scenarios | Files not parsed; incompatible granularity | Consultancies |

## Data-readiness ordering (qualitative, not final product ranking)

- A: TransitFeed QA, FleetSignal, TransitReliability — core data observed, historical depth/decoding still open.
- B: BikeBalance, BikeConnect, FleetDisruption, TransitAccess — useful sources but material operational or geographic inputs still needed.
- C: DemandGap, RainImpact, MobilityCost — core demand/weather/financial data still unverified at required granularity.

## Evaluation gates

1. Evidence: inspect payload, permissions, history, null rate, temporal alignment and alternatives.
2. Problem: name actual user, current workaround and measurable cost; do not invent interview findings.
3. Agent: choose tools dynamically, verify result, human review when needed; deterministic compute for metrics/optimization.
4. Prototype: demonstrate genuine end-to-end task with authorized public or labelled synthetic data.
5. Compare by official rubric only after eligibility check; avoid numerical scores unsupported by demo evidence.

Keep project and track selection open. Research is not a deployed product.
