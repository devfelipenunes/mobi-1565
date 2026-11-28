import {isMode,fromVehicleGeoJSON} from "../../lib/mobility-contract";
export const dynamic="force-dynamic";
export async function GET(request:Request){
  const send=(body:unknown,status:number)=>Response.json(body,{status,headers:{"Cache-Control":"no-store"}});
  const mode=new URL(request.url).searchParams.get("mode")??"bus";
  if(!isMode(mode))return send({state:"invalid_mode"},400);
  const origin=process.env.MOBILITY_API_ORIGIN;
  if(!origin || process.env.MOBILITY_LIVE_SAMPLE_ENABLED!=="1")return send({state:"not_configured"},503);
  try{
    const base=new URL(origin);
    if(base.protocol!=="https:" || base.username || base.password || base.pathname!=="/" || base.search || base.hash)return send({state:"invalid_configuration"},503);
    const url=new URL(mode==="bicycle"?"/v1/bicycles/sample":"/v1/vehicles/sample",base);
    if(mode!=="bicycle")url.searchParams.set("mode",mode);url.searchParams.set("limit","5");
    const r=await fetch(url,{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(12000)});
    if(r.status===429)return send({state:"busy"},429);
    if(!r.ok)return send({state:"unavailable"},r.status===503?503:502);
    try{return send(fromVehicleGeoJSON(await r.json(),mode),200);}
    catch{return send({state:"invalid_response"},502);}
  }catch{return send({state:"unavailable"},502);}
}
