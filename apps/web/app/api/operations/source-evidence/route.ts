import {upstreamFailure} from "../../../lib/upstream-error.ts";
import {backendBase} from "../../../lib/backend-url.ts";
import {parseSourceEvidence} from "../../../lib/source-evidence.ts";
export const dynamic="force-dynamic";
export async function GET(){
 const send=(body:unknown,status:number)=>Response.json(body,{status,headers:{"Cache-Control":status===200?"public, max-age=60, s-maxage=300":"no-store"}});
 try{const base=backendBase();if(!base)return send({state:"not_configured"},503);
 const r=await fetch(new URL("v1/operations/source-evidence",base),{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(4000)});
 if(!r.ok)return upstreamFailure(r);return send(parseSourceEvidence(await r.json()),200);
 }catch{return send({state:"unavailable"},502);}
}
