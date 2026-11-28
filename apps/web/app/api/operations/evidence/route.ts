import {upstreamFailure} from "../../../lib/upstream-error.ts";
import {backendBase} from "../../../lib/backend-url.ts";
import {parseEvidence} from "../../../lib/operation-evidence.ts";
export const dynamic="force-dynamic";
export async function GET(){
 const send=(body:unknown,status:number)=>Response.json(body,{status,headers:{"Cache-Control":status===200?"public, max-age=60, s-maxage=300, stale-while-revalidate=600":"no-store"}});
 try{
  const base=backendBase();if(!base)return send({state:"not_configured"},503);
  const r=await fetch(new URL("v1/operations/evidence",base),{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(4000)});
  if(!r.ok)return upstreamFailure(r);
  return send(parseEvidence(await r.json()),200);
 }catch{return send({state:"unavailable"},502);}
}
