export const dynamic = "force-dynamic";

export async function GET() {
  const response = (status: string, code: number, extra: Record<string, unknown> = {}) =>
    Response.json({status,...extra},{status:code,headers:{"Cache-Control":"no-store"}});
  const origin = process.env.MOBILITY_API_ORIGIN;
  if (!origin) return response("not_configured",503);
  try {
    const url = new URL(origin);
    if (url.protocol !== "https:" || url.username || url.password || url.pathname !== "/" || url.search || url.hash)
      return response("invalid_configuration",503);
    // Origin comes exclusively from server environment, never a browser parameter.
    const upstream = await fetch(new URL("/health",url), {cache:"no-store",redirect:"error",signal:AbortSignal.timeout(4000)});
    if (!upstream.ok) return response("unavailable",502,{upstream_status:upstream.status});
    const body: unknown = await upstream.json();
    if (!body || typeof body!=="object" || !("service" in body) || body.service!=="mobility-api" || !("status" in body) || body.status!=="ok")
      return response("invalid_response",502);
    return response("ok",200,{service:"mobility-api",upstream_checked:false});
  } catch {
    return response("unavailable",502);
  }
}
