import {backendBase} from "../../../lib/backend-url.ts";
import {parseMinutePositions} from "../../../lib/cco-minute-display.ts";
export const dynamic="force-dynamic";
export async function GET(req:Request){
 const q=new URL(req.url).searchParams,line=q.get("line")??"",raw=q.get("frame")??"0";
 const send=(body:unknown,status:number)=>Response.json(body,{status,headers:{"Cache-Control":status===200?"public,max-age=300,s-maxage=300":"no-store"}});
 if([...q.keys()].some(k=>!["line","frame"].includes(k)||q.getAll(k).length!==1)||line.length>32||!/^\d{1,2}$/.test(raw)||Number(raw)>89)return send({state:"invalid_filter"},400);
 try{const base=backendBase();if(!base)return send({state:"not_configured"},503);const u=new URL("v1/operations/display/minute-positions",base);u.searchParams.set("line",line);u.searchParams.set("frame",raw);const r=await fetch(u,{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(6000)});if(!r.ok)return send({state:"unavailable"},r.status===404||r.status===503?503:502);const x=await r.json();parseMinutePositions(x,Number(raw),line);return send(x,200);}catch{return send({state:"unavailable"},502);}
}
