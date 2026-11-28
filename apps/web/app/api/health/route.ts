export function GET() {
  return Response.json({ status: "ok", service: "mobility-web", scope: "foundation", upstream_checked: false }, { headers: { "Cache-Control": "no-store" } });
}
