import {backendBase} from "../../../lib/backend-url.ts";
import {upstreamFailure} from "../../../lib/upstream-error.ts";
import {parseRecent} from "../../../lib/gtfs-recent.ts";
export const dynamic="force-dynamic";
export async function GET(req:Request){
 const q=new URL(req.url).searchParams,line=q.get("line")??"",direction=q.get("direction")??"";
 const send=(body:unknown,status:number)=>Response.json(body,{status,headers:{"Cache-Control":"no-store"}});
 if([...q.keys()].some(k=>!["line","direction"].includes(k)||q.getAll(k).length!==1)||line.length>32||!["","0","1"].includes(direction))return send({state:"invalid_filter"},400);
 try{const base=backendBase();if(!base)return send({state:"not_configured"},503);
 const u=new URL("v1/sources/recent-positions",base);u.searchParams.set("line",line);u.searchParams.set("direction",direction);
 const r=await fetch(u,{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(5000)});if(!r.ok)return r.status===404?send({state:"not_configured"},503):upstreamFailure(r);
 const raw=await r.text();if(raw.length>512*1024)return send({state:"invalid_response"},502);const d=JSON.parse(raw),v=parseRecent(d,line,direction);
 // Explicit projection prevents any private metadata from crossing the BFF.
 return send({kind:"gtfs_recent_positions",source:"gtfs.bus",coverage_verified:false,identity_crosswalk_verified:false,line,direction,max_age_seconds:180,...v,points:v.points.map(({mode,...p})=>p)},200);
 }catch{return send({state:"unavailable"},502);}
}
