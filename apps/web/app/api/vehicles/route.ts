import { backendBase } from "../../lib/backend-url.ts";
import {isMode,fromVehicleGeoJSON} from "../../lib/mobility-contract.ts";
export const dynamic="force-dynamic";
export async function GET(request:Request){
  const send=(body:unknown,status:number)=>Response.json(body,{status,headers:status===200&&process.env.MOBILITY_LIVE_CACHE_ENABLED==="1"?{"Cache-Control":"public, max-age=0, must-revalidate","Vercel-CDN-Cache-Control":"public, s-maxage=30"}:{"Cache-Control":"no-store"}});
  const requestUrl=new URL(request.url);
  const mode=requestUrl.searchParams.get("mode")??"bus";
  if(!isMode(mode))return send({state:"invalid_mode"},400);
  if(requestUrl.search!==""&&requestUrl.search!==("?mode="+mode))return send({state:"invalid_query"},400);
  if(process.env.MOBILITY_LIVE_SAMPLE_ENABLED!=="1")return send({state:"not_configured"},503);
  let base:URL|null;
  try{base=backendBase();}catch{return send({state:"invalid_configuration"},503);}
  if(!base)return send({state:"not_configured"},503);
  try{
    const url=new URL(mode==="bicycle"?"v1/bicycles/sample":"v1/vehicles/sample",base);
    if(mode!=="bicycle")url.searchParams.set("mode",mode);url.searchParams.set("limit","5");
    const r=await fetch(url,{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(12000)});
    if(r.status===429)return send({state:"busy"},429);
    if(!r.ok)return send({state:"unavailable"},r.status===503?503:502);
    try{return send(fromVehicleGeoJSON(await r.json(),mode),200);}
    catch{return send({state:"invalid_response"},502);}
  }catch{return send({state:"unavailable"},502);}
}
