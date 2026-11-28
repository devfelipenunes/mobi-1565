# Web foundation

Run npm install and npm run dev in this directory (Node 22+). npm run build validates the initial interface. No live data, tracking or product-specific feature. Generate and commit the npm lockfile after a verified installation.

Vercel project: root directory apps/web, framework Next.js, production branch main; Git integration should create preview deployments for PRs. Do not store tokens in the repository. /api/health is web liveness only.

Separate API project: apps/api, FastAPI; connect via a server-side environment variable once API deployment and access policy are verified. Avoid cross-origin browser calls and public unrestricted proxies. No database needed for this initial foundation.
