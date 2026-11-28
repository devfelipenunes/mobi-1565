import {upstreamFailure} from "../../../lib/upstream-error.ts";
import {backendBase} from "../../../lib/backend-url.ts";
import {parseContext} from "../../../lib/context-evidence.ts";
export const dynamic="force-dynamic";
export async function GET(){
 const respond=(b:unknown,status:number)=>Response.json(b,{status,headers:{"Cache-Control":status===200?"public, max-age=60":"no-store"}});
 try{const base=backendBase();if(!base)return respond({state:"not_configured"},503);
 const r=await fetch(new URL("v1/operations/capabilities",base),{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(4000)});
 if(!r.ok)return upstreamFailure(r);
 return respond(parseContext(await r.json()),200);
 }catch{return respond({state:"unavailable"},502);}
}
