import {backendBase} from "../../../lib/backend-url.ts";
export const dynamic="force-dynamic";
export async function GET(request:Request){
 const send=(body:unknown,status:number)=>Response.json(body,{status,headers:{"Cache-Control":status===200?"public, max-age=60, s-maxage=300":"no-store"}});
 const q=new URL(request.url).searchParams,id=q.get("id"),offset=q.get("offset")??"0";
 if(id!==null&&!/^[0-9a-f]{20}$/.test(id)||!/^\d{1,5}$/.test(offset)||Number(offset)>10000)return send({state:"invalid_query"},400);
 try{const base=backendBase();if(!base)return send({state:"not_configured"},503);const url=new URL(id?"v1/operations/events/"+id:"v1/operations/events",base);if(!id){url.searchParams.set("offset",offset);url.searchParams.set("limit","20");}const r=await fetch(url,{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(4000)});if(!r.ok)return send({state:"unavailable"},r.status===404?404:502);const x=await r.json();if(id){if(x.event?.id!==id||x.event.historical!==true||x.investigation?.public_notice_allowed!==false)return send({state:"invalid_response"},502);}else if(x.kind!=="retrospective_candidates"||!Array.isArray(x.items)||x.items.length>20||x.items.some((e:{historical?:boolean})=>e.historical!==true))return send({state:"invalid_response"},502);return send(x,200);}catch{return send({state:"unavailable"},502);}
}
