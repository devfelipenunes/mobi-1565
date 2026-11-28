# CCO — single management frontend
- U01 one shell at /, legacy aliases redirect; historical evidence, reports, GTFS, territory, official review and notice previews embedded.
- U02 full filtered map: 4,274 candidate observations / 1,728 stops.
- U03 line/direction filters consistent across map, rank and queue.
- U04/U05 new reproducible GTFS network and historical receipt position export, pending CI and browser integration. Static display geometry is downsampled; no routing/ETA. Positions omit vehicle IDs and are not active fleet counts.
- U06 receipt-causal aggregate replay materialized from successful run 46167330584, 90 minutes, 75,067 estimated passages; prefix checks 15/30/60. UI/API pending exact commit CI.
- U07 search versioned GTFS catalog by code, ID or itinerary. Configured alternate GTFS file does not yet support search.
- U08 selected-line profile pending; U09 territorial summary in historical section; U10 official August records by consortium, no reconciliation to November.
- U11/U12 use current main R19 evidence policy in candidate details, not a calibrated probability or LLM. Agent integration and queue ordering pending.
- U13/U14/U15 visual, performance and exact-SHA regression checks, merge only passing PR. No live monitoring, real notices, authenticated persistent review or financial inference.

## Follow-up PR 73
- U04/U05: versioned snapshots from 46167991571; hashes match prior experiment. Network 961 shapes / 61,486 display vertices; 18 receipt frames of 2,744–2,790 positions, no original vehicle IDs, no interpolation. One management Rede tab, lazy queries and map layers. CI required.
- U08: per-line six date/direction groups, ranking denominators when available, queue drill-through. U10: official consortium totals, separate time window. U11: deterministic evidence checklist requiring human review, no external LLM. U12: optional global server-side order by support, ratio, stable ID; not a severity probability. U09: territorial summary remains approximate and retrospective, not official neighborhood-level map. U13/U14: regression and performance checks required; production deployment separately verify. U15: main already includes merged PR 67; follow-up must pass tests before merge.
