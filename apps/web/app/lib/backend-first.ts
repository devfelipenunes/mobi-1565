import {parseCandidatePage,type Candidate} from "./investigation-evidence.ts";
export type Overview={observations:number;rankings:number;components:{nominal_long:number;dual_long:number};snapshot_sha256:string;source_run:string};
export type Detail={item:Record<string,unknown>;snapshot_sha256:string;source_run:string};
export type SourceEntry={id:string;mode:string;format:string;capability:string;live:boolean};
const obj=(v:unknown):v is Record<string,unknown>=>!!v&&typeof v==="object"&&!Array.isArray(v);
const count=(v:unknown):v is number=>typeof v==="number"&&Number.isSafeInteger(v)&&v>=0;
const hash=(v:unknown)=>typeof v==="string"&&/^[a-f0-9]{64}$/.test(v);
const idPattern=/^[a-f0-9]{24}$/;
function envelope(v:unknown):Record<string,unknown>{
 if(!obj(v)||v.schema_version!==2||v.kind!=="historical_investigation_catalog"||v.historical_only!==true||!hash(v.snapshot_sha256)||typeof v.source_run!=="string"||!/^https:\/\/github\.com\/devfelipenunes\/mobi-1565\/actions\/runs\/\d+$/.test(v.source_run))throw Error("envelope");return v;
}
export function parseOverview(raw:unknown):Overview{
 const d=envelope(raw),c=d.components;if(!count(d.observations)||!count(d.rankings)||!obj(c)||!count(c.nominal_long)||!count(c.dual_long)||c.nominal_long>d.observations||c.dual_long>d.observations)throw Error("overview");
 return {observations:d.observations,rankings:d.rankings,components:{nominal_long:c.nominal_long,dual_long:c.dual_long},snapshot_sha256:String(d.snapshot_sha256),source_run:String(d.source_run)};
}
export function parseDetail(raw:unknown,kind:"candidate"|"episode",id:string):Detail{
 const d=envelope(raw),x=d.item;if(!idPattern.test(id)||!obj(x)||x.id!==id)throw Error("identity");
 if(kind==="candidate"){parseCandidatePage({...d,collection:"items",total:1,offset:0,limit:1,has_more:false,items:[x]},0,1);}
 else if(!["nominal_long","dual_long"].includes(String(x.kind))||!count(x.observations)||x.observations<1||typeof x.line!=="string"||!x.line||!["0","1"].includes(String(x.direction_id))||!["2026-11-07","2026-11-14","2026-11-21"].includes(String(x.date))||typeof x.start_utc!=="string"||typeof x.end_utc!=="string"||!Number.isFinite(Date.parse(x.start_utc))||!Number.isFinite(Date.parse(x.end_utc))||Date.parse(x.end_utc)<Date.parse(x.start_utc)||typeof x.max_ratio!=="number"||!Number.isFinite(x.max_ratio)||x.max_ratio<2)throw Error("episode");
 return {item:x,snapshot_sha256:String(d.snapshot_sha256),source_run:String(d.source_run)};
}
export function matchesDetail(detail:Detail,expected:{id:string;line:string;date:string;direction_id:string},snapshot:string):boolean{
 return detail.snapshot_sha256===snapshot&&["id","line","date","direction_id"].every(k=>detail.item[k]===expected[k as keyof typeof expected]);
}
export function parseSources(raw:unknown):SourceEntry[]{
 if(!obj(raw)||raw.semantics!=="catalog, not a live health check"||!Array.isArray(raw.sources)||raw.sources.length>50)throw Error("sources");
 const ids=new Set<string>();return raw.sources.map(x=>{if(!obj(x)||typeof x.id!=="string"||!x.id||ids.has(x.id)||typeof x.mode!=="string"||typeof x.format!=="string"||typeof x.capability!=="string"||typeof x.live!=="boolean")throw Error("source");ids.add(x.id);return {id:x.id,mode:x.mode,format:x.format,capability:x.capability,live:x.live};});
}
export function replayGeoFrame(minute:number):number{if(!Number.isInteger(minute)||minute<0||minute>89)throw Error("minute");return Math.floor(minute/5);}
export function availableBy(availableAt:string,clock:string):boolean{return Number.isFinite(Date.parse(availableAt))&&Number.isFinite(Date.parse(clock))&&Date.parse(availableAt)<=Date.parse(clock);}
