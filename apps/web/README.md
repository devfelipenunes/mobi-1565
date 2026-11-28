# Web foundation
Node 22+. From repository root, use `vercel dev --local` to run both services with platform-injected bindings. `npm ci` and `npm run build` in apps/web validate the standalone frontend.

Vercel project root: repository root (not apps/web). The root vercel.json exposes only the web service; FastAPI is internal. /api/health is web liveness, /api/backend-health tests the binding, and /api/vehicles provides bounded validated samples. MOBILITY_API_URL is generated at runtime; never configure it manually in Vercel. The historical map sample remains available when live queries are disabled. See docs/architecture/vercel-services.md.
