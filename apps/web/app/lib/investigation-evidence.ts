export type Candidate={id:string;date:string;line:string;direction_id:string;stop_id:string;start_utc:string;end_utc:string;interval_s:number;nominal_s:number;ratio:number;prior_median_s:number|null;prior_intervals:number;dual_reference:boolean;support?:string;source_sha256:string};
export type CandidatePage={historical_only:true;collection:"items";total:number;offset:number;limit:number;has_more:boolean;items:Candidate[];source_run:string;snapshot_sha256:string};
const obj=(x:unknown):x is Record<string,unknown>=>!!x&&typeof x==="object"&&!Array.isArray(x);
const int=(x:unknown):x is number=>typeof x==="number"&&Number.isSafeInteger(x)&&x>=0;
const positive=(x:unknown):x is number=>typeof x==="number"&&Number.isFinite(x)&&x>0;
const days=["2026-11-07","2026-11-14","2026-11-21"];
export function parseCandidatePage(x:unknown,offset:number,limit:number):CandidatePage{
 if(!obj(x)||x.schema_version!==2||x.kind!=="historical_investigation_catalog"||x.historical_only!==true||x.collection!=="items"||!int(x.total)||x.total>4274||x.offset!==offset||x.limit!==limit||!Array.isArray(x.items)||x.items.length!==Math.min(limit,Math.max(0,x.total-offset))||x.has_more!==(offset+limit<x.total)||typeof x.snapshot_sha256!=="string"||!(/^[a-f0-9]{64}$/).test(x.snapshot_sha256)||typeof x.source_run!=="string"||!(/^https:\/\/github\.com\/devfelipenunes\/mobi-1565\/actions\/runs\/\d+$/).test(x.source_run))throw Error("page");
 const ids=new Set<string>();
 for(const c of x.items){if(!obj(c)||typeof c.id!=="string"||!(/^[a-f0-9]{24}$/).test(c.id)||ids.has(c.id)||typeof c.date!=="string"||!days.includes(c.date)||typeof c.line!=="string"||!c.line||c.line.length>32||typeof c.stop_id!=="string"||!c.stop_id||!["0","1"].includes(String(c.direction_id))||typeof c.start_utc!=="string"||typeof c.end_utc!=="string"||!positive(c.interval_s)||!positive(c.nominal_s)||!positive(c.ratio)||c.ratio<2||Math.abs(c.ratio-c.interval_s/c.nominal_s)>0.0001||!int(c.prior_intervals)||(c.prior_median_s!==null&&!positive(c.prior_median_s))||typeof c.dual_reference!=="boolean"||c.state!=="retrospective_candidate"||typeof c.source_sha256!=="string"||!(/^[a-f0-9]{64}$/).test(c.source_sha256))throw Error("candidate");
 if(!Number.isFinite(Date.parse(c.start_utc))||!Number.isFinite(Date.parse(c.end_utc))||Math.abs((Date.parse(c.end_utc)-Date.parse(c.start_utc))/1000-c.interval_s)>0.01)throw Error("interval");
 ids.add(c.id);}
 return x as unknown as CandidatePage;
}
