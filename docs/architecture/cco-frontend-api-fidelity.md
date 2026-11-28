# CCO frontend V1 — integration and API fidelity

Reference: PR #72 (visual hierarchy, map-first workflow), #73 (integrated display API). This is a code-based review, not a verified rendered parity audit. Preserve PR #72 branch. PR #74 independently restores data fidelity and overlaps workspace files; reconcile before merge.

## Contract inventory / actual integration
| UI | BFF | Scope and constraints |
|---|---|---|
| Queue | /api/operations/investigations | Candidate observations; paginated; day, line, direction, dual and order. Not confirmed events. |
| Map evidence | /api/cco/geometry-summary | Filtered full stop aggregation; snapshot and total must match candidate catalog. Count is not severity. |
| Static network | /api/cco/display?view=network | line and direction; 494 routes, 961 simplified display shapes, no routing or ETA. |
| Historical GPS | /api/cco/display?view=positions | 18 frames, 21 Nov only; line but no direction. Independent receipt frames, no interpolation or fleet count. |
| Replay | /api/cco/replay | Historical aggregate availability, separate from vehicle positions. |
| Episodes, ranking, members | /api/cco/catalog | Nominal/dual overlap; no official violation. Preserve linked snapshot and denominators. |
| Line and operators | /api/cco/intelligence?view=line / operators | Historical profile and official August totals; cannot reconcile with November. |
| Guidance | /api/cco/intelligence?view=guidance | Deterministic checklist, candidate ID and snapshot verified; not LLM. |
| Context / historical reports | /api/operations/context, /api/operations/review, /api/operations/lines | Existing historical components and sources; no live claim. |
| Decisions | localStorage | Demo only, not authenticated persistent API. |

## Missing or incomplete
- Consistent episode-level geometry, map-to-episode binding and global stop drilldown: current click only selects a matching candidate on the current page. API needs bounded stop/episode filter for complete drilldown.
- GPS positions need compatible date/direction and vehicle identity policy before cross-date or direction comparison. Never sum frames into fleet counts.
- Reliable basemap depends on external tiles; neutral coordinate fallback remains disclosed. Offline styled basemap not yet provided.
- No validated geospatial polygon source for favelas or official accessibility metrics; PR #72 assets require source/geometry verification.
- Contract/km indicators and estimated financial exposure require versioned API with provenance, tariff period, coverage and validated methodology; PR #75 hardcodes one window and is not integrated here.
- No intervention simulation or predicted gain validated. Planning tab prioritizes investigation, no fabricated benefit. No LLM runtime; no authenticated/persisted decision or external notice.
- Missing visual regression comparison with prototype and exact SHA hosted verification. CI must pass before merge.

## FE01–FE18
FE01 partial scoped style consolidation; FE02 primary five tabs + secondary tools; FE03 map-first operation; FE04 independent validated network and historical GPS layers; FE05 layer controls/fullscreen; FE06 queue support chips and controls; FE07 map click current-page linkage/provenance disclosure partial; FE08 truthful KPI labels; FE09 existing line profile retained; FE10 official departures ratio bars; FE11 bounded ranking-based planning; FE12 secondary nav; FE13 limited charts; FE14 typography and spacing; FE15 independent layer error/loading states; FE16 responsive CSS and keyboard controls pending runtime verification; FE17 screenshot parity pending; FE18 new E2E plus existing suite pending CI. No claim of complete visual parity or deploy.

## Integration round 2
Ported PR #74 coverage, support policy, episode membership and export, grouped queue, scope continuity and historical fixes. Corrected its type and test syntax errors. Added optional bounded stop_id filter at FastAPI and validated BFF; independent stop page checks total against full GTFS summary, snapshot and scope; can select observations outside current queue page. A selected episode member can focus its verified stop. Grouped episodes are not independent incident coordinates. CI and rendered parity pending. No financial, LLM or intervention claims.
