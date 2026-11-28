import {upstreamFailure} from "../../../lib/upstream-error.ts";
import {backendBase} from "../../../lib/backend-url.ts";
import {parseStopSummary} from "../../../lib/cco-geometry.ts";
export const dynamic="force-dynamic";
export async function GET(req:Request){
 const send=(x:unknown,status:number)=>Response.json(x,{status,headers:{"Cache-Control":status===200?"public, max-age=60":"no-store"}});
 const q=new URL(req.url).searchParams,snapshot=q.get("snapshot")??"",day=q.get("day")??"",line=q.get("line")??"",dual=q.get("dual_only")??"false",direction=q.get("direction")??"";
 if([...q.keys()].some(k=>!["snapshot","day","line","dual_only","direction"].includes(k)||q.getAll(k).length!==1)||!(/^[a-f0-9]{64}$/).test(snapshot)||!["","2026-11-07","2026-11-14","2026-11-21"].includes(day)||!["","0","1"].includes(direction)||line.length>32||!["true","false"].includes(dual))return send({state:"invalid_filter"},400);
 try{const base=backendBase();if(!base)return send({state:"not_configured"},503);const u=new URL("v1/operations/investigations/geometry-summary",base);u.search=new URLSearchParams({snapshot,day,line,direction,dual_only:dual}).toString();const r=await fetch(u,{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(4000)});if(!r.ok)return upstreamFailure(r);return send(parseStopSummary(await r.json(),{snapshot,day,line,direction,dual:dual==="true"}),200);}catch{return send({state:"unavailable"},502);}
}
