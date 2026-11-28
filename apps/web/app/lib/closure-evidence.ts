import {parseCandidatePage} from "./investigation-evidence.ts";
export type Row=Record<string,string|number|boolean|null>;
export type Coverage={scope:string;days:string[];intervals:number;nominal_reference:number;source_run:string};
export type EvidencePage={reference_coverage?:Coverage;support_policy?:string;episode_id?:string|null;historical_only:true;total:number;offset:number;limit:number;has_more:boolean;items:Row[];source_run?:string;source?:string;snapshot_sha256?:string;totals?:Record<string,number>};
export type Mode="rankings"|"episodes"|"members"|"official";
const obj=(v:unknown):v is Record<string,unknown>=>!!v&&typeof v==="object"&&!Array.isArray(v);
const n=(v:unknown):v is number=>typeof v==="number"&&Number.isSafeInteger(v)&&v>=0;
const finite=(v:unknown):v is number=>typeof v==="number"&&Number.isFinite(v)&&v>=0;
const histDays=["2026-11-07","2026-11-14","2026-11-21"];
const id=(v:unknown)=>typeof v==="string"&&/^[a-f0-9]{24}$/.test(v);
export function parseClosurePage(v:unknown,mode:Mode,offset:number):EvidencePage{
 if(mode!=="official"){
  if(!obj(v)||v.support_policy!=="R19-history3-stops3"||!obj(v.reference_coverage))throw Error("policy");
  const c=v.reference_coverage;if(c.scope!=="all_eligible_intervals_in_selected_days_not_line_filter"||!Array.isArray(c.days)||c.days.some(d=>!histDays.includes(d))||!n(c.intervals)||!n(c.nominal_reference)||c.nominal_reference>c.intervals||c.source_run!=="https://github.com/devfelipenunes/mobi-1565/actions/runs/46161993916")throw Error("coverage");
 }
 if(mode==="members"){const p=parseCandidatePage(v,offset,25);if(!obj(v)||!id(v.episode_id)||p.items.some(r=>!["dual_supported","nominal_only_no_history","nominal_only_history_disagrees","indeterminate"].includes(String((r as unknown as Row).support))))throw Error("member support");return p as unknown as EvidencePage;}
 if(!obj(v)||v.historical_only!==true||!n(v.total)||v.total>5000||v.offset!==offset||v.limit!==25||v.has_more!==(offset+25<v.total)||!Array.isArray(v.items)||v.items.length!==Math.min(25,Math.max(0,v.total-offset)))throw Error("page");
 if(mode==="official"){
  if(v.kind!=="official_departure_aggregates"||v.system!=="RIO"||v.reconciliation!=="not_comparable"||v.source!=="https://docs.google.com/spreadsheets/d/15YGAXCdHeDH2kANS_vo1jvK9oJPG2oupLl6nTZWMBco/edit"||!obj(v.totals)||!n(v.totals.planned)||!n(v.totals.performed)||!n(v.totals.records))throw Error("official");
 }else if(v.kind!=="historical_investigation_catalog"||v.schema_version!==2||v.collection!==mode||v.source_run!=="https://github.com/devfelipenunes/mobi-1565/actions/runs/46163264208"||typeof v.snapshot_sha256!=="string"||!(/^[a-f0-9]{64}$/).test(v.snapshot_sha256))throw Error("scope");
 for(const r of v.items){
  if(!obj(r)||typeof r.date!=="string")throw Error("row");
  if(mode==="official"){if(!/^2026-08-(2[4-9]|3[01])$/.test(r.date)||!["GTU","TUSE"].includes(String(r.consortium))||typeof r.service!=="string"||typeof r.direction!=="string"||!n(r.planned)||!n(r.performed)||!n(r.records)||r.records===0)throw Error("official row");}
  else {if(!histDays.includes(r.date)||typeof r.line!=="string"||!["0","1"].includes(String(r.direction_id)))throw Error("context");
   if(mode==="rankings"){if(!n(r.eligible_intervals)||r.eligible_intervals<20||!n(r.nominal_long)||!n(r.dual_long)||r.dual_long>r.nominal_long||r.nominal_long>r.eligible_intervals||!finite(r.nominal_long_rate)||Math.abs(r.nominal_long_rate-r.nominal_long/r.eligible_intervals)>0.000001)throw Error("rank");}
   else if(!["dual_multistop_review","dual_limited_review","nominal_review","indeterminate"].includes(String(r.support))||!id(r.id)||!["nominal_long","dual_long"].includes(String(r.kind))||r.state!=="retrospective_component"||!n(r.observations)||r.observations<1||!finite(r.max_ratio)||typeof r.start_utc!=="string"||typeof r.end_utc!=="string"||!Number.isFinite(Date.parse(r.start_utc))||!Number.isFinite(Date.parse(r.end_utc))||Date.parse(r.end_utc)<Date.parse(r.start_utc))throw Error("episode");
  }
 }
 return v as unknown as EvidencePage;
}
export type Territory={historical_only:true;source:string;nominal_intervals:number;joined:number;above_twice_nominal:number;cohorts:{kind:string;common:number;persistent:number;top20_overlap:number;prior:{groups:number;intervals:number;long:number};other:{groups:number;intervals:number;long:number}}[]};
export function parseTerritory(v:unknown):Territory{
 if(!obj(v)||v.kind!=="historical_territorial_summary"||v.historical_only!==true||v.source!=="https://github.com/devfelipenunes/mobi-1565/actions/runs/46163546506"||v.nominal_intervals!==102387||v.joined!==102387||v.above_twice_nominal!==4274||!Array.isArray(v.cohorts)||v.cohorts.length!==2)throw Error("territory");
 for(const c of v.cohorts){if(!obj(c)||!["spatial","spatiotemporal"].includes(String(c.kind))||!n(c.common)||!n(c.persistent)||c.persistent>c.common||!n(c.top20_overlap)||c.top20_overlap>20||!obj(c.prior)||!obj(c.other))throw Error("cohort");for(const g of [c.prior,c.other])if(!n(g.groups)||!n(g.intervals)||g.intervals===0||!n(g.long)||g.long>g.intervals)throw Error("counts");}
 return v as unknown as Territory;
}
export function evidenceCSV(rows:Row[],keys:string[]):string{
 const quote=(v:unknown)=>{let s=v==null?"":String(v);if(/^[=+\-@\t\r\n]/.test(s))s="'"+s;return '"'+s.replace(/"/g,'""')+'"';};
 return [keys.map(quote).join(";"),...rows.map(r=>keys.map(k=>quote(r[k])).join(";"))].join("\r\n");
}
