# Final QA — engineering and hosted gates
QA01–04,08: full-population reconciliation and historical scope merged by PR #105. QA05–06: sequential benchmark and readiness merged by PR #103.
QA07: limit analysis request body by actual bytes while streaming, reject malformed or oversized input before external calls; explicit final tool_choice none and same tool definitions for provider compatibility. Preserve optional authorization, do not expose or change tokens.
QA09: explicit single authorized hosted smoke via scripts/smoke_hosted_agent.py. Set RIO_INTEGRA_DEPLOY_URL and CCO_ANALYSIS_TOKEN in a private shell environment. Run from apps/api: python scripts/smoke_hosted_agent.py. A fallback is a failed generative acceptance, not a model success. Manual quality review of output still needed. Do not execute with unapproved credentials or costs.
QA10: 56 requests at each of 4/8 workers, mixed historical endpoints, result and unique request-ID validation. Offline shared process; not a network, distributed or production capacity test. Existing API CI only.
QA11: hosted health and minute frame 89 for line 301 returned historical data; /api/backend-ready returned 404 at the checked public alias (version drift). Exact deployed SHA and integrated browser flow still required.
QA12: do not freeze until all P0 gates are confirmed; no force deployment or extra product scope.

Baseline measured at 6e4f1a2cd67262d5ea05d6969b31ab32149f3b6b in run 46183117038: 115 unit tests passed; 4 workers 56/56, 57.56 req/s, median 52.79 ms, p95 137.36 ms; 8 workers 56/56, 53.25 req/s, median 147.18 ms, p95 265.27 ms. Peak 156452 KiB. Revalidate on integrated head, including newly merged CCO chat.
