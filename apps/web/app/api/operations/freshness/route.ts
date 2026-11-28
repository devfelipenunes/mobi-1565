import {upstreamFailure} from "../../../lib/upstream-error.ts";
import {backendBase} from "../../../lib/backend-url.ts";
export const dynamic="force-dynamic";
export async function GET(){
  const send=(body:unknown,status:number)=>Response.json(body,{status,headers:{"Cache-Control":"no-store"}});
  try{
    const base=backendBase();
    if(!base)return send({state:"not_configured"},503);
    const r=await fetch(new URL("v1/sources/freshness",base),{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(4000)});
    if(!r.ok)return upstreamFailure(r);
    const d=await r.json();
    if(d.kind!=="operational_source_status"||d.coverage_verified!==false||!Array.isArray(d.sources)||d.sources.length!==3)return send({state:"invalid_response"},502);
    return send(d,200);
  }catch{return send({state:"unavailable"},502);}
}
