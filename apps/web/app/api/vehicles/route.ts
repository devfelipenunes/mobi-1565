import {upstreamFailure} from "../../lib/upstream-error.ts";
import { backendBase } from "../../lib/backend-url.ts";
import {isMode,fromVehicleGeoJSON} from "../../lib/mobility-contract.ts";
export const dynamic="force-dynamic";
export async function GET(request:Request){
  const send=(body:unknown,status:number)=>Response.json(body,{status,headers:{"Cache-Control":"no-store"}});
  const mode=new URL(request.url).searchParams.get("mode")??"bus";
  if(!isMode(mode))return send({state:"invalid_mode"},400);
  if(process.env.MOBILITY_LIVE_SAMPLE_ENABLED!=="1")return send({state:"not_configured"},503);
  let base:URL|null;
  try{base=backendBase();}catch{return send({state:"invalid_configuration"},503);}
  if(!base)return send({state:"not_configured"},503);
  try{
    const url=new URL(mode==="bicycle"?"v1/bicycles/sample":"v1/vehicles/sample",base);
    if(mode!=="bicycle")url.searchParams.set("mode",mode);url.searchParams.set("limit","5");
    const r=await fetch(url,{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(12000)});
    if(!r.ok)return upstreamFailure(r);
    try{return send(fromVehicleGeoJSON(await r.json(),mode),200);}
    catch{return send({state:"invalid_response"},502);}
  }catch{return send({state:"unavailable"},502);}
}
