import {upstreamFailure} from "../../../lib/upstream-error.ts";
import {backendBase} from "../../../lib/backend-url.ts";
export const dynamic="force-dynamic";
export async function GET(request:Request){
 const send=(body:unknown,status:number)=>Response.json(body,{status,headers:{"Cache-Control":status===200?"public, max-age=60, s-maxage=300":"no-store"}});
 const params=new URL(request.url).searchParams,raw=params.get("offset")??"0",q=params.get("q")??"";
 if([...params.keys()].some(k=>!["offset","q"].includes(k)||params.getAll(k).length!==1)||q.length>64||!/^\d{1,6}$/.test(raw)||Number(raw)>100000)return send({state:"invalid_offset"},400);
 try{
  const base=backendBase();if(!base)return send({state:"not_configured"},503);
  const url=new URL("v1/network/lines",base);url.searchParams.set("offset",raw);url.searchParams.set("limit","25");if(q.trim())url.searchParams.set("q",q.trim());
  const r=await fetch(url,{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(4000)});
  if(!r.ok)return upstreamFailure(r);
  const x=await r.json();
  if(!Array.isArray(x.items)||x.items.length>25||typeof x.has_more!=="boolean"||x.offset!==Number(raw)||x.static!==true||x.items.some((i:Record<string,unknown>)=>!i||["id","short_name","long_name","route_type"].some(k=>typeof i[k]!=="string")))return send({state:"invalid_response"},502);
  return send(x,200);
 }catch{return send({state:"unavailable"},502);}
}
