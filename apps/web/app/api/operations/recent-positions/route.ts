import {backendBase} from "../../../lib/backend-url.ts";
import {parseRecent} from "../../../lib/prototype-recent.ts";
export const dynamic="force-dynamic";
export async function GET(req:Request){
 const send=(body:unknown,status:number,cache="no-store")=>Response.json(body,{status,headers:{"Cache-Control":cache}});
 if(new URL(req.url).searchParams.size)return send({state:"invalid_filter"},400);
 try{const base=backendBase();if(!base)return send({state:"not_configured"},503);
 const r=await fetch(new URL("v1/operations/display/recent-positions",base),{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(8000)});
 if(!r.ok)return send({state:"unavailable"},r.status===404||r.status===503?503:502);
 const raw=await r.text();if(raw.length>512*1024)return send({state:"invalid_response"},502);
 const d=parseRecent(JSON.parse(raw));
 // Shared CDN cache when supported; no global quota guarantee across backend instances.
 return send(d,200,"public, max-age=0, s-maxage=60");
 }catch{return send({state:"unavailable"},502);}
}
