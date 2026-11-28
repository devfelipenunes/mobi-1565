export const dynamic="force-dynamic";
export async function GET(request:Request){
  const send=(body:unknown,status:number)=>Response.json(body,{status,headers:{"Cache-Control":"no-store"}});
  const mode=new URL(request.url).searchParams.get("mode")??"bus";
  if(!["bus","brt","tram"].includes(mode))return send({state:"invalid_mode"},400);
  const origin=process.env.MOBILITY_API_ORIGIN;
  if(!origin || process.env.MOBILITY_LIVE_SAMPLE_ENABLED!=="1")return send({state:"not_configured"},503);
  try{
    const base=new URL(origin);
    if(base.protocol!=="https:" || base.username || base.password || base.pathname!=="/" || base.search || base.hash)return send({state:"invalid_configuration"},503);
    const url=new URL("/v1/vehicles/sample",base);
    url.searchParams.set("mode",mode);url.searchParams.set("limit","5");
    const r=await fetch(url,{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(6000)});
    if(!r.ok)return send({state:"unavailable"},r.status===503?503:502);
    const b=await r.json();
    if(b.type!=="FeatureCollection" || !["data","empty"].includes(b.state) || !Array.isArray(b.features) || b.features.length>5)return send({state:"invalid_response"},502);
    const points=[];let received_at="";
    for(const f of b.features){
      const c=f.geometry?.coordinates;
      if(f.type!=="Feature"||f.geometry?.type!=="Point"||!Array.isArray(c)||c.length!==2||!Number.isFinite(c[0])||!Number.isFinite(c[1])||Math.abs(c[0])>180||Math.abs(c[1])>90||f.properties?.mode!==mode)return send({state:"invalid_response"},502);
      points.push({id:"sample-"+points.length,longitude:c[0],latitude:c[1]});
      const stamp=f.properties.received_at;
      if(typeof stamp==="string"&&Number.isFinite(Date.parse(stamp))&&(!received_at||Date.parse(stamp)>Date.parse(received_at)))received_at=stamp;
    }
    if((b.state==="data")!==Boolean(points.length))return send({state:"invalid_response"},502);
    return send({state:b.state,points,received_at:received_at||null},200);
  }catch{return send({state:"unavailable"},502);}
}
