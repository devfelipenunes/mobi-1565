import {backendBase} from "../../../lib/backend-url.ts";
import {catalogQuery,parseCatalogPage,parseCoverage} from "../../../lib/cco-catalog.ts";
import {parseCandidatePage} from "../../../lib/investigation-evidence.ts";
export const dynamic="force-dynamic";
export async function GET(request:Request){
 const send=(body:unknown,status:number)=>Response.json(body,{status,headers:{"Cache-Control":"no-store"}});
 let q:ReturnType<typeof catalogQuery>;try{q=catalogQuery(new URL(request.url).searchParams);}catch{return send({state:"invalid_filter"},400);}
 try{
  const base=backendBase();if(!base)return send({state:"not_configured"},503);
  const url=new URL("v1/operations/investigations/"+q.path,base);url.search=q.params.toString();
  const r=await fetch(url,{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(4000)});
  if(r.status===404)return send({state:"not_found"},404);if(!r.ok)return send({state:"unavailable"},502);
  const raw:unknown=await r.json();
  if(q.view==="members"){const p=parseCandidatePage(raw,q.offset,q.limit);const meta=raw as Record<string,unknown>;if(meta.episode_id!==q.episode||meta.support_policy!=="R19-history3-stops3"||p.items.some(c=>!["dual_supported","nominal_only_no_history","nominal_only_history_disagrees","indeterminate"].includes(String(c.support))))throw Error("member scope");const coverage=parseCoverage(meta.reference_coverage);if(p.items.some(c=>!coverage.days.includes(c.date)))throw Error("member date");return send({episode_id:q.episode,support_policy:meta.support_policy,reference_coverage:coverage,historical_only:true,collection:p.collection,total:p.total,offset:p.offset,limit:p.limit,has_more:p.has_more,source_run:p.source_run,snapshot_sha256:p.snapshot_sha256,items:p.items.map(c=>({id:c.id,date:c.date,line:c.line,direction_id:c.direction_id,stop_id:c.stop_id,start_utc:c.start_utc,end_utc:c.end_utc,interval_s:c.interval_s,nominal_s:c.nominal_s,ratio:c.ratio,prior_median_s:c.prior_median_s,prior_intervals:c.prior_intervals,dual_reference:c.dual_reference,support:c.support,source_sha256:c.source_sha256}))},200);}
  return send(parseCatalogPage(raw,q),200);
 }catch{return send({state:"unavailable"},502);}
}
