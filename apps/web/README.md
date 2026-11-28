# Web foundation
Node 22+. Run npm install and npm run dev. npm run build checks TypeScript and Next compilation. Generate and commit a verified npm lockfile before relying on reproducible builds.

Vercel project root: apps/web. Main is production, branches are previews. /api/health is liveness only. /api/backend-health uses server-only MOBILITY_API_ORIGIN and returns 503 when unconfigured, 502 for upstream errors. Protected backend requires an authorized server-to-server access policy; do not remove deployment protection to make checks pass.

The MapLibre component has a neutral local style and uses explicitly synthetic points, no external tiles or live data. Browser/WebGL testing and a real map provider with suitable terms remain separate tasks.
