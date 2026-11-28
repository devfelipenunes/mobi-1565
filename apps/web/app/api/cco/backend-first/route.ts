import {upstreamFailure} from "../../../lib/upstream-error.ts";
import {backendBase} from "../../../lib/backend-url.ts";
import {parseOverview,parseDetail,parseSources} from "../../../lib/backend-first.ts";
export const dynamic="force-dynamic";
export async function GET(req:Request){
 const q=new URL(req.url).searchParams,view=q.get("view")??"",id=q.get("id")??"";
 const send=(x:unknown,status:number)=>Response.json(x,{status,headers:{"Cache-Control":status===200?"public, max-age=60":"no-store"}});
 if([...q.keys()].some(k=>!["view","id"].includes(k)||q.getAll(k).length!==1)||!["overview","candidate","episode","sources","version"].includes(view)||(["candidate","episode"].includes(view)?!/^[a-f0-9]{24}$/.test(id):q.has("id")))return send({state:"invalid_filter"},400);
 try{const base=backendBase();if(!base)return send({state:"not_configured"},503);
 const path=view==="overview"?"v1/operations/investigations":view==="candidate"?"v1/operations/investigations/candidates/"+id:view==="episode"?"v1/operations/investigations/episodes/"+id:view==="sources"?"v1/sources":"version";
 const r=await fetch(new URL(path,base),{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(4000)});
 if(!r.ok)return upstreamFailure(r);
 const d=await r.json();
 if(view==="overview")return send(parseOverview(d),200);
 if(view==="candidate"||view==="episode")return send(parseDetail(d,view,id),200);
 if(view==="sources")return send({sources:parseSources(d),semantics:"catalog, not a live health check"},200);
 if(d.service!=="mobility-api"||typeof d.api_version!=="string"||!/^\d+\.\d+\.\d+$/.test(d.api_version))throw Error("version");
 return send({service:d.service,api_version:d.api_version},200);
 }catch{return send({state:"unavailable"},502);}
}
