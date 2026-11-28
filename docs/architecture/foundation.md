# Mobility foundation (proposed ADR-001)

Scope: public urban mobility in Rio de Janeiro. No final product or track selected.

- Monorepo, modular Python backend, separate web app. Keep research separate from production modules.
- FastAPI app root is apps/api, with the mobility package inside that root to simplify independent deployment. Next.js root is apps/web.
- Source-namespaced identifiers are strings; never silently equate ITS and GTFS identifiers. UTC aware timestamps; observed and received times separate. Null is unknown, not zero. WGS84 coordinates; GeoJSON uses longitude first.
- Feed ports distinguish data, empty, invalid, unavailable. Concrete clients, rate limits, pagination, caching and licensing checks follow observed feed contracts.
- Vercel functions are stateless. Durable observations, replay files, long-running ingestion, large geospatial workloads and workers need separate storage/compute decisions. Never treat local serverless disk as durable.
- The health endpoint checks application liveness only, not upstream data.
- Do not introduce product rules, LLM orchestration, mandatory database or expensive services until needed. No production API data or secrets in fixtures.
- Use deterministic tests and low-volume optional live probes. Verify official contest rules and hidden-case isolation.
