# Foundation release gates
Scope: reusable Rio urban mobility infrastructure, not a selected product.

- [x] Product-independent contracts, source namespaces, temporal and spatial helpers.
- [x] ITS, GTFS, GBFS and ArcGIS observed in bounded live checks.
- [x] Static and live HTTP query evidence (in-process, real sources).
- [x] Local DuckDB/Parquet persistence and explicit aggregate ingestion.
- [x] Browser integration over trusted HTTPS, synthetic upstream fixture (PR #36).
- [ ] Release-hardening CI and recovery checks.
- [ ] Reproducible transitive dependency lockfiles validated by clean install.
- [ ] Current production Git SHA verified for both Vercel projects.
- [ ] Hosted frontend-to-backend health verified without disabling protection.
- [ ] Live public demo enabled only after applicable source terms, rate controls and access policy validated.
- [ ] Real map-basemap usage validated with attribution and suitable provider.
- [ ] Durable cloud persistence: choose only when product retention and volume justify it; local persistence is not cloud durability.

Operational defaults: live samples disabled; no external basemap by default; sample endpoints bounded; concurrency gate is process-local only. No paid services, global rate limiter, or durable cloud store provisioned. Never claim readiness of a newer deployment from an older health endpoint.
