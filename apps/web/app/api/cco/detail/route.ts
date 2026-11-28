import {upstreamFailure} from "../../../lib/upstream-error.ts";
import {backendBase} from "../../../lib/backend-url.ts";
import {detailQuery,parseDetail} from "../../../lib/cco-detail.ts";
export const dynamic="force-dynamic";
export async function GET(req:Request){const send=(body:unknown,status:number)=>Response.json(body,{status,headers:{"Cache-Control":status===200?"public, max-age=60, s-maxage=300":"no-store"}});let q;try{q=detailQuery(new URL(req.url).searchParams);}catch{return send({state:"invalid_filter"},400);}
try{const b=backendBase();if(!b)return send({state:"not_configured"},503);const u=new URL("v1/operations/detail/"+q.view,b);u.search=q.params.toString();const r=await fetch(u,{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(4000)});if(!r.ok)return upstreamFailure(r);return send(parseDetail(await r.json(),q),200);}catch{return send({state:"unavailable"},502);}}
