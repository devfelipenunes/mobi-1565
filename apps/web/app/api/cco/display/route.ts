import {upstreamFailure} from "../../../lib/upstream-error.ts";
import {backendBase} from "../../../lib/backend-url.ts";
import {parseNetwork,parsePositions} from "../../../lib/cco-display.ts";
export const dynamic="force-dynamic";
export async function GET(req:Request){
 const q=new URL(req.url).searchParams,view=q.get("view")??"",line=q.get("line")??"",direction=q.get("direction")??"",raw=q.get("frame")??"0";
 const send=(body:unknown,status:number)=>Response.json(body,{status,headers:{"Cache-Control":status===200?"public, max-age=300, s-maxage=300":"no-store"}});
 if([...q.keys()].some(k=>!["view","line","direction","frame"].includes(k)||q.getAll(k).length!==1)||!["network","positions"].includes(view)||line.length>32||!["","0","1"].includes(direction)||!/^\d{1,2}$/.test(raw)||Number(raw)>17||view==="positions"&&!!direction||view==="network"&&q.has("frame"))return send({state:"invalid_filter"},400);
 try{const base=backendBase();if(!base)return send({state:"not_configured"},503);const u=new URL("v1/operations/display/"+view,base);u.searchParams.set("line",line);if(view==="network")u.searchParams.set("direction",direction);else u.searchParams.set("frame",raw);const r=await fetch(u,{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(6000)});if(!r.ok)return upstreamFailure(r);const x=await r.json();if(view==="network")parseNetwork(x,line,direction);else parsePositions(x,Number(raw),line);return send(x,200);}catch{return send({state:"unavailable"},502);}
}
