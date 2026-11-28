# F08 — Evaluation rubric, not a selection

Official criteria: impact 30, agent 20, product 15, engineering 15, idea 10, presentation 10. [Rules](https://github.com/jucmaluco/builders-day-rio/blob/main/README.md), [Mobility track](https://github.com/jucmaluco/builders-day-rio/blob/main/mobilidade/README.md).

Do not invent numeric jury scores without a deployed demo and measured tests. All candidates are presently unvalidated as products. Historical research artifact, not the current release status. The official mobility track requires a public working deploy; ETA CSVs, event CSV and triage CSV are optional. The open track requires a real user and central agent. No user was confirmed in this research round.

| Candidate | Evidence already observed | Critical experiment | Agent decision to demonstrate | Track eligibility |
|---|---|---|---|---|
| TransitFeed QA | GTFS and ITS mismatch samples | Geometry/temporal association and incident ground truth | Select diagnostic tools, distinguish plausible causes | Open conditional; city eligible with a working product |
| FleetSignal | Provider-specific lag and missingness | Targeted sampling and review by integrator | Decide what to investigate and escalate | Same |
| TransitReliability | Three public historical arrival sets | Measure headways and coverage, compare planned | Prioritize incident with evidence | Strong city fit; ETA optional |
| BikeBalance | 402 stations, 20 empty/7 full in snapshot | Transfer baseline with transparent synthetic constraints | Choose transfer strategy and verify feasibility | Open conditional |
| BikeConnect | GBFS + GTFS + GIS | Actual walk/cycle and future availability uncertainty | Compare feasible connections | Open conditional; city eligible with a working product |
| MobilityCost | CKAN metadata | Parse comparable historical financial files | Reconcile units/dates before decision | Open conditional |
| RainImpact | Weather snapshot, rainfall zones, repeated failures | Alternative weather source and verified incidents | Distinguish exposure from confirmed disruption | Open conditional; city eligible with a working product |
| DemandGap | Ticketing datasets located | Parse aggregate demand granularity | Reject unsupported supply-demand claims | Open conditional; city eligible with a working product |
| FleetDisruption | OSRM response | Authorized closure input and constrained job replan | Choose feasible assignment with priorities | Open conditional |
| TransitAccess | Census layer and GTFS stops | Sector proximity and network accessibility | Evaluate investment scenarios, cite assumptions | Open conditional |

## Evidence gates

Impact: real user, measured task baseline and attributable improvement. Agent: tool selection, structured evidence, uncertainty and human review. Product: deploy and test by non-team user. Engineering: reproducibility, data integrity, failure handling, tests. Idea: concrete competitor comparison. Pitch: six-minute live walkthrough plus measured results. No score for hypothetical benefits as if proven.

Keep track/product undecided until explicit approval. Scope experiments in parallel and only select after comparing evidence. No hidden-case queries.
