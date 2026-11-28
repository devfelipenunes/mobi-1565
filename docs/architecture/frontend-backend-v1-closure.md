# FB01–FB08 — finite integration closure
- FB01: existing Qualidade tab displays validated offline historical readiness, including partial 503; no inference of live coverage.
- FB02–03: shared sanitized upstream error mapping across existing read bridges, with validated X-Request-ID on failures, no raw response or arbitrary headers. 500 upstream maps to 502 with internal_error. Existing success parsers unchanged.
- FB04: readiness BFF 6s and browser 8s; common scoped consumer default 8s to allow slower 6s map calls. Preserve existing historical cache policies and no-store live/diagnostic responses; no blanket stale fallback.
- FB05: quality pilot effects use existing deferred/cancellable fetch utility, avoiding abandoned Strict Mode requests; no automatic polling or retries. Actual request count/latency requires hosted measurement.
- FB06: primary queue, scoped consumers and quality panels display differentiated errors, never infer results. Other legacy panels keep their prior states.
- FB07: strict readiness contract requires seven known checks, historical scope, status coherence, and no upstream/pilot verification. Existing data contract validation unchanged.
- FB08: require web runtime and build checks, review and hosted release smoke. No new screens or paid infrastructure, no force build.
