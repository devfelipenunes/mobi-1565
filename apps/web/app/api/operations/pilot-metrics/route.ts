import {upstreamFailure} from "../../../lib/upstream-error.ts";
import {backendBase} from "../../../lib/backend-url.ts";
export const dynamic="force-dynamic";
export async function GET(){
  const send=(body:unknown,status:number)=>Response.json(body,{status,headers:{"Cache-Control":"no-store"}});
  try{
    const base=backendBase();if(!base)return send({state:"not_configured"},503);
    const r=await fetch(new URL("v1/sources/pilot-metrics?mode=bus",base),{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(4000)});
    if(!r.ok)return upstreamFailure(r);
    const d=await r.json();
    if(d.kind!=="operational_pilot_metrics"||d.mode!=="bus"||d.coverage_verified!==false||d.field_validated!==false||
       ![d.received_observations,d.estimated_passages,d.observed_intervals,d.candidate_count].every(n=>Number.isSafeInteger(n)&&n>=0)||
       !Number.isFinite(Date.parse(d.cutoff))||!Number.isFinite(Date.parse(d.start))||
       !Array.isArray(d.candidates)||d.candidates.length>50||!Array.isArray(d.limitations)||
       !/^[a-f0-9]{64}$/.test(d.gtfs_sha256)||!/^[a-f0-9]{64}$/.test(d.materialization_sha256))return send({state:"invalid_response"},502);
    return send(d,200);
  }catch{return send({state:"unavailable"},502);}
}
