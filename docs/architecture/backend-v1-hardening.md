# B01–B08 — finite backend V1 hardening

Scope: existing historical CCO demo and optional live sample. No feature expansion, paid infrastructure, new provider, automatic polling or authentication project.

| Round | Change / release gate |
|---|---|
| B01 | Offline HTTP checks for critical demo paths, bad inputs, disabled feeds and request IDs. Hosted smoke remains a separate gate. |
| B02 | Add typed readiness and consistent sanitized unexpected-error envelope; preserve existing success and expected HTTP error bodies. |
| B03 | GTFS archive cache keyed by file identity and timestamps, bounded to one version; historical episode context/day indexes. Benchmark and compare before claiming speedup. |
| B04 | Preserve existing snapshot hashes, denominators, missing data and historical labels; test existing cross-asset reconciliation and named case 301. |
| B05 | Preserve disabled-by-default live reads and process-local limits; test disabled feed responses. No claim of distributed quotas. |
| B06 | Offline /ready validates seven required asset loaders. /health remains liveness; pilot configured is not pilot verified. |
| B07 | Reuse shared bounded SHA-256 loader for operational detail and drilldown. Keep existing CI checks and research workflows to avoid breaking branch protection. |
| B08 | Both API checks must pass on reviewed PR SHA; then check frontend integration/hosted release once. No force deployments. |

The cache is per process, not distributed; replacing a GTFS file invalidates the cache on the next request. Parsed GTFS rows still stream per query. External snapshot directory, when configured, must contain the corresponding hash-named raw JSON assets. Readiness is not a source availability probe. Real pilot uptime and deployment are not inferred from offline tests.

Local gate: cd apps/api; python -m pip install -r requirements.txt -r requirements-test.txt; python -m unittest discover -s tests -v. Run the frontend's existing checks if the API contracts change. Report any unavailable hosted or upstream validation explicitly.
