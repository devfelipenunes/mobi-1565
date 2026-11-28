import {upstreamFailure} from "../../../lib/upstream-error.ts";
import {backendBase} from "../../../lib/backend-url.ts";
import {parseReplay} from "../../../lib/cco-replay.ts";
export const dynamic="force-dynamic";
export async function GET(){try{const base=backendBase();if(!base)return Response.json({state:"not_configured"},{status:503,headers:{"Cache-Control":"no-store"}});const r=await fetch(new URL("v1/operations/replay",base),{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(4000)});if(!r.ok)return upstreamFailure(r);const d=await r.json();parseReplay(d);return Response.json(d,{headers:{"Cache-Control":"public, max-age=300"}});}catch{return Response.json({state:"unavailable"},{status:502,headers:{"Cache-Control":"no-store"}});}}
