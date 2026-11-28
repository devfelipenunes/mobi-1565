import {upstreamFailure} from "../../../lib/upstream-error.ts";
import {backendBase} from "../../../lib/backend-url.ts";
import {parseCandidatePage} from "../../../lib/investigation-evidence.ts";
export const dynamic="force-dynamic";
export async function GET(request:Request){
 const send=(body:unknown,status:number)=>Response.json(body,{status,headers:{"Cache-Control":status===200?"public, max-age=60, s-maxage=300":"no-store"}});
 const q=new URL(request.url).searchParams,raw=q.get("offset")??"0",day=q.get("day")??"",line=q.get("line")??"",dual=q.get("dual_only")??"false",direction=q.get("direction")??"",order=q.get("order")??"",stop=q.get("stop_id")??"";
 if([...q.keys()].some(k=>!["offset","day","line","dual_only","direction","order","stop_id"].includes(k)||q.getAll(k).length!==1)||!["","review"].includes(order)||!["","0","1"].includes(direction)||!/^\d{1,5}$/.test(raw)||Number(raw)>4274||!["","2026-11-07","2026-11-14","2026-11-21"].includes(day)||line.length>32||stop.length>128||!["true","false"].includes(dual))return send({state:"invalid_filter"},400);
 try{const base=backendBase();if(!base)return send({state:"not_configured"},503);
 const url=new URL("v1/operations/investigations/candidates",base);url.searchParams.set("offset",raw);url.searchParams.set("limit","25");url.searchParams.set("dual_only",dual);if(day)url.searchParams.set("day",day);if(line)url.searchParams.set("line",line);if(direction)url.searchParams.set("direction",direction);if(order)url.searchParams.set("order",order);if(stop)url.searchParams.set("stop_id",stop);
 const r=await fetch(url,{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(4000)});
 if(!r.ok)return upstreamFailure(r);const data=parseCandidatePage(await r.json(),Number(raw),25);
 if(data.items.some(c=>(day&&c.date!==day)||(line&&c.line!==line)||(direction&&String(c.direction_id)!==direction)||(dual==="true"&&!c.dual_reference)||(stop&&c.stop_id!==stop)))return send({state:"invalid_response"},502);
 return send(data,200);
 }catch{return send({state:"unavailable"},502);}
}
