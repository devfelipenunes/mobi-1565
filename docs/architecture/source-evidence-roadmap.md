# Sources roadmap
Read-only snapshots: ITS 28 Nov 2026 16:10 UTC, first 30 records per provider (120); official RIO extraction 24–31 Aug 2026, 2442 rows. Provenance and limitations remain visible; no live polling or finance claims. Sources recorded in Notion.
- P0 F06: repeated paginated provider samples; measure freshness and missing IDs separately from match, stratify by regime.
- P0 F07/F08: obtain authorized same-period GPS and official SPPO/RIO extracts; normalize service date, regime, consortium, service, direction, window and unit.
- P0 F09/F10: reconstruct departures with coverage and compare against official data only on matched scopes; never compare stop passages with departures.
- P0: expose verified historical investigations and evidence drilldown through bounded BFF routes; add UI and tests.
- P1 F11/F12: classify discrepancies, reconcile official contracts/versions; no automatic penalties.
- P1 F13: update PRD evidence; maintain provenance, coverage, timestamps and abstention.
- P2: 1746/Jaé/COR/weather only after access and compatible data.
