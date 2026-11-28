import {backendBase} from "../../../lib/backend-url.ts";
export const dynamic="force-dynamic";
export async function GET(request:Request){
 const send=(body:unknown,status:number)=>Response.json(body,{status,headers:{"Cache-Control":status===200?"public, max-age=60, s-maxage=300":"no-store"}});
 const raw=new URL(request.url).searchParams.get("offset")??"0";
 if(!/^\d{1,6}$/.test(raw)||Number(raw)>100000)return send({state:"invalid_offset"},400);
 try{
  const base=backendBase();if(!base)return send({state:"not_configured"},503);
  const url=new URL("v1/network/lines",base);url.searchParams.set("offset",raw);url.searchParams.set("limit","25");
  const r=await fetch(url,{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(4000)});
  if(!r.ok)return send({state:"unavailable"},r.status===503?503:502);
  const x=await r.json();
  if(!Array.isArray(x.items)||x.items.length>25||typeof x.has_more!=="boolean"||x.offset!==Number(raw)||x.static!==true||x.items.some((i:Record<string,unknown>)=>!i||["id","short_name","long_name","route_type"].some(k=>typeof i[k]!=="string")))return send({state:"invalid_response"},502);
  return send(x,200);
 }catch{return send({state:"unavailable"},502);}
}
