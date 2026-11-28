import {upstreamFailure} from "../../../lib/upstream-error.ts";
import {backendBase} from "../../../lib/backend-url.ts";
import {parseClosurePage,parseTerritory,type Mode} from "../../../lib/closure-evidence.ts";
export const dynamic="force-dynamic";
export async function GET(request:Request){
 const send=(body:unknown,status:number)=>Response.json(body,{status,headers:{"Cache-Control":status===200?"public, max-age=60":"no-store"}});
 const q=new URL(request.url).searchParams,mode=q.get("mode")??"",offset=q.get("offset")??"0",day=q.get("day")??"",line=q.get("line")??"",direction=q.get("direction")??"",kind=q.get("kind")??"dual_long",id=q.get("id")??"";
 if(!["rankings","episodes","members","official","territory"].includes(mode)||!/^\d{1,5}$/.test(offset)||Number(offset)>5000||line.length>32||!["","0","1","I","V","C"].includes(direction)||!["nominal_long","dual_long"].includes(kind)|| (mode==="members"&&!/^[a-f0-9]{24}$/.test(id))||(day&&!(mode==="official"?/^2026-08-(2[4-9]|3[01])$/:/^2026-11-(07|14|21)$/).test(day)))return send({state:"invalid_filter"},400);
 if(mode!=="official"&&direction&&!["0","1"].includes(direction))return send({state:"invalid_filter"},400);
 try{const base=backendBase();if(!base)return send({state:"not_configured"},503);
 const path=mode==="territory"?"territorial-summary":mode==="official"?"official-departures":mode==="members"?"investigations/episodes/"+id+"/observations":"investigations/"+mode;
 const u=new URL("v1/operations/"+path,base);
 if(mode!=="territory"){u.searchParams.set("offset",offset);u.searchParams.set("limit","25");if(mode!=="members"){if(day)u.searchParams.set("day",day);if(line)u.searchParams.set("line",line);if(direction)u.searchParams.set("direction",direction);if(mode==="episodes")u.searchParams.set("kind",kind);}}
 const r=await fetch(u,{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(4000)});if(!r.ok)return upstreamFailure(r);
 const j=await r.json();if(mode==="territory")return send(parseTerritory(j),200);
 const p=parseClosurePage(j,mode as Mode,Number(offset));if(mode==="members"&&p.episode_id!==id)return send({state:"invalid_response"},502);if(mode!=="official"&&mode!=="members"&&day&&p.reference_coverage?.days.join(",")!==day)return send({state:"invalid_response"},502);if(mode!=="members"&&p.items.some(x=>(day&&x.date!==day)||(line&&(mode==="official"?x.service:x.line)!==line)||(direction&&String(mode==="official"?x.direction:x.direction_id)!==direction)||(mode==="episodes"&&x.kind!==kind)))return send({state:"invalid_response"},502);
 return send(p,200);
 }catch{return send({state:"unavailable"},502);}
}
