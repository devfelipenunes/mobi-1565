import {upstreamFailure} from "../../../lib/upstream-error.ts";
import {backendBase} from "../../../lib/backend-url.ts";
import {analyticsQuery,validateAnalytics} from "../../../lib/cco-analytics.ts";
export const dynamic="force-dynamic";
export async function GET(req:Request){const send=(body:unknown,status:number)=>Response.json(body,{status,headers:{"Cache-Control":status===200?"public, max-age=60, s-maxage=300":"no-store"}});let q;try{q=analyticsQuery(new URL(req.url).searchParams);}catch{return send({state:"invalid_filter"},400);}
 try{const base=backendBase();if(!base)return send({state:"not_configured"},503);const u=new URL("v1/operations/analytics/"+q.view,base);u.search=q.params.toString();const r=await fetch(u,{signal:AbortSignal.timeout(4000),redirect:"error",cache:"no-store"});if(!r.ok)return upstreamFailure(r);return send(validateAnalytics(await r.json(),q),200);}catch{return send({state:"unavailable"},502);}}
