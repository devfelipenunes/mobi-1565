export const days=["2026-11-07","2026-11-14","2026-11-21"];
export type Daily={date:string;intervals:number;nominal:number;no_key:number;outside_band:number;ambiguous:number;long:number;long_components:number;dual:number|null;dual_components:number|null;short:number;short_components:number;short_multistop:number;supply_scheduled:number;supply_comparable:number;supply_insufficient:number;supply_ambiguous:number;supply_below_half:number;ewt_p95_minutes:number;ewt_weighted_minutes:number;ewt_intervals:number;replay_reference:number;replay_matched:number;replay_p95_s:number};
export type Recurrent={line:string;direction:string;comparable_days:number;positive_days:number;eligible:number;long:number;rate:number;daily:{date:string;eligible:number;long:number;dual:number|null}[]};
export type Hotspot={id:string;longitude:number;latitude:number;observation_count:number;distinct_stops:number;distinct_lines:number;positive_days:number;dual:number;lines:{line:string;count:number}[]};
export type Overview={kind:string;day:string;rows:Daily[];research_source:string;scope:string;recurrence:{comparable_groups:number;by_number_of_days:Record<string,number>}|null};
export type Quality={telemetry:{source:string;minute_utc:string;total:number;providers:{provider:string;system:string;n:number;service:number;shape:number;trip:number;direction:number;planned_trip:number;hdop:number;signal:number;delay_upper_median:number}[]};official:{source:string;system:string;start:string;end:string;planned:number;performed:number;consortia:string[];reconciliation:string}};
export type OperatorReference={line:string;system:string;period:string[];consortia:string[];planned:number|null;performed:number|null;records:number|null;reconciliation:string;source:string};
export type Page<T>={total:number;offset:number;limit:number;has_more:boolean;items:T[];source_run:string};
const object=(v:unknown):v is Record<string,unknown>=>!!v&&typeof v==="object"&&!Array.isArray(v);
const count=(v:unknown):v is number=>typeof v==="number"&&Number.isSafeInteger(v)&&v>=0;
const num=(v:unknown):v is number=>typeof v==="number"&&Number.isFinite(v);
export function analyticsQuery(q:URLSearchParams){
 const view=q.get("view")??"overview",day=q.get("day")??"",line=q.get("line")??"",direction=q.get("direction")??"",offset=q.get("offset")??"0";
 const allowed:Record<string,string[]>={overview:["day"],recurrence:["line","direction","offset"],hotspots:["day","line","direction","offset"],quality:[],"operator-links":["line"]};
 if(!Object.hasOwn(allowed,view)||[...q.keys()].some(k=>!["view",...allowed[view]].includes(k)||q.getAll(k).length!==1)||!["",...days].includes(day)||line.length>32||!["","0","1"].includes(direction)||!/^\d{1,4}$/.test(offset)||Number(offset)>1000||view==="operator-links"&&!line.trim())throw Error("filter");
 const params=new URLSearchParams();for(const k of allowed[view])if(q.get(k))params.set(k,q.get(k)!);
 return {view,day,line,direction,offset:Number(offset),params};
}
export function validateAnalytics(v:unknown,q:ReturnType<typeof analyticsQuery>){
 if(!object(v)||v.historical_only!==true||typeof v.snapshot_sha256!=="string"||!/^[a-f0-9]{64}$/.test(v.snapshot_sha256)||typeof v.source_run!=="string"||!/^https:\/\/github\.com\/devfelipenunes\/mobi-1565\/actions\/runs\/\d+$/.test(v.source_run))throw Error("envelope");
 if(q.view==="overview"){
 if(v.kind!=="cco_analytics_overview"||v.day!==q.day||v.scope!=="citywide_selected_days_not_line"||!Array.isArray(v.rows)||v.rows.length!==(q.day?1:3))throw Error("overview");
 const seen=new Set();for(const d of v.rows){if(!object(d)||typeof d.date!=="string"||!days.includes(d.date)||q.day&&d.date!==q.day||seen.has(d.date))throw Error("date");seen.add(d.date);
 const keys=["intervals","nominal","no_key","outside_band","ambiguous","long","long_components","short","short_components","short_multistop","supply_scheduled","supply_comparable","supply_insufficient","supply_ambiguous","supply_below_half","ewt_intervals","replay_reference","replay_matched","replay_p95_s"] as const;
 if(keys.some(k=>!count(d[k]))||!num(d.ewt_p95_minutes)||!num(d.ewt_weighted_minutes))throw Error("metrics");const x=d as unknown as Daily;
 if(x.nominal+x.no_key+x.outside_band+x.ambiguous!==x.intervals||x.long>x.nominal||x.short>x.nominal||x.short_components>x.short||x.short_multistop>x.short_components||x.long_components>x.long||x.supply_comparable+x.supply_insufficient+x.supply_ambiguous!==x.supply_scheduled||x.supply_below_half>x.supply_comparable||x.ewt_intervals>x.nominal||x.replay_matched>x.replay_reference||(x.date===days[0]?(x.dual!==null||x.dual_components!==null):(!count(x.dual)||!count(x.dual_components)||x.dual>x.long||x.dual_components>x.dual)))throw Error("denominator");}
 }else if(q.view==="recurrence"||q.view==="hotspots"){
 if(v.kind!==(q.view==="recurrence"?"cco_line_recurrence":"cco_candidate_hotspots")||v.line!==q.line||v.direction!==q.direction||q.view==="hotspots"&&v.day!==q.day||!count(v.total)||v.offset!==q.offset||v.limit!==25||v.has_more!==(q.offset+25<v.total)||!Array.isArray(v.items)||v.items.length!==Math.min(25,Math.max(0,v.total-q.offset)))throw Error("page");
 for(const x of v.items){if(!object(x))throw Error("row");if(q.view==="recurrence"){if(typeof x.line!=="string"||q.line&&x.line!==q.line||!["0","1"].includes(String(x.direction))||q.direction&&x.direction!==q.direction||!count(x.comparable_days)||!count(x.positive_days)||x.comparable_days>3||x.positive_days>x.comparable_days||!count(x.eligible)||x.eligible<20||!count(x.long)||x.long>x.eligible||!num(x.rate)||Math.abs(x.rate-x.long/x.eligible)>1e-6||!Array.isArray(x.daily)||x.daily.length!==x.comparable_days)throw Error("recurrence");}else if(typeof x.id!=="string"||!num(x.longitude)||Math.abs(x.longitude)>180||!num(x.latitude)||Math.abs(x.latitude)>90||!count(x.observation_count)||!count(x.distinct_lines)||!count(x.distinct_stops)||!count(x.dual)||x.dual>x.observation_count||!Array.isArray(x.lines))throw Error("hotspot");}
 }else if(q.view==="quality"){if(v.kind!=="cco_source_quality"||!object(v.telemetry)||!Array.isArray(v.telemetry.providers)||!object(v.official)||v.official.reconciliation!=="not_comparable")throw Error("quality");}
 else if(v.kind!=="cco_operator_reference"||v.line!==q.line||v.system!=="RIO"||v.reconciliation!=="not_comparable"||!Array.isArray(v.consorcia)&&!Array.isArray(v.consortia))throw Error("operator");
 return v;
}
