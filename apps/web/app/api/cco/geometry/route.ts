import {backendBase} from "../../../lib/backend-url.ts";
import {parseGeometry} from "../../../lib/cco-geometry.ts";
export const dynamic="force-dynamic";
export async function GET(req:Request){
 const send=(x:unknown,status:number)=>Response.json(x,{status,headers:{"Cache-Control":"no-store"}});
 const q=new URL(req.url).searchParams,ids=(q.get("ids")??"").split(","),snapshot=q.get("snapshot")??"";
 if([...q.keys()].some(k=>!["ids","snapshot"].includes(k)||q.getAll(k).length!==1)||ids.length>25||new Set(ids).size!==ids.length||ids.some(x=>!(/^[a-f0-9]{24}$/).test(x))||!(/^[a-f0-9]{64}$/).test(snapshot))return send({state:"invalid_filter"},400);
 try{const base=backendBase();if(!base)return send({state:"not_configured"},503);
 const u=new URL("v1/operations/investigations/geometry",base);u.search=new URLSearchParams({ids:ids.join(","),snapshot}).toString();
 const r=await fetch(u,{signal:AbortSignal.timeout(4000),cache:"no-store",redirect:"error"});
 if(r.status===404||r.status===409)return send({state:"unavailable"},r.status);
 if(!r.ok)return send({state:"unavailable"},502);
 return send(parseGeometry(await r.json(),ids,snapshot),200);
 }catch{return send({state:"unavailable"},502);}
}
