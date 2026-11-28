import {backendBase} from "../../lib/backend-url.ts";
import {parseReadiness} from "../../lib/backend-readiness.ts";
import {requestId,upstreamFailure} from "../../lib/upstream-error.ts";
export const dynamic="force-dynamic";
export async function GET(){
 const send=(body:unknown,status:number)=>Response.json(body,{status,headers:{"Cache-Control":"no-store"}});
 let base:URL|null;
 try{base=backendBase();}catch{return send({state:"invalid_configuration"},503);}
 if(!base)return send({state:"not_configured"},503);
 try{
  const r=await fetch(new URL("ready",base),{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(6000)});
  if(r.status!==200&&r.status!==503)return upstreamFailure(r);
  try{
   const data=parseReadiness(await r.json(),r.status);
   const headers=new Headers({"Cache-Control":"no-store"});
   const id=requestId(r.headers);if(id)headers.set("X-Request-ID",id);
   return Response.json(data,{status:r.status,headers});
  }catch{return send({state:"invalid_response"},502);}
 }catch{return send({state:"unavailable"},502);}
}
