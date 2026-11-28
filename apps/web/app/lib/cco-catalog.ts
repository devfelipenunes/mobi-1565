export const supportLabels:Record<string,string>={dual_multistop_review:"Dupla referência em múltiplas paradas",dual_limited_review:"Dupla referência limitada",nominal_review:"Revisão nominal",dual_supported:"Dupla referência",nominal_only_no_history:"Sem histórico suficiente",nominal_only_history_disagrees:"Histórico não confirma",indeterminate:"Indeterminado"};
export type Coverage={scope:"all_eligible_intervals_in_selected_days_not_line_filter";days:string[];intervals:number;nominal_reference:number;source_run:string};
export type View="episodes"|"rankings";
export type Episode={support:string;id:string;kind:"nominal_long"|"dual_long";date:string;line:string;direction_id:"0"|"1";observations:number;max_ratio:number;start_utc:string;end_utc:string};
export type Ranking={date:string;line:string;direction_id:"0"|"1";eligible_intervals:number;nominal_long:number;dual_long:number;nominal_long_rate:number};
export type CatalogPage={reference_coverage:Coverage;support_policy:"R19-history3-stops3";historical_only:true;collection:View;total:number;offset:number;limit:number;has_more:boolean;source_run:string;snapshot_sha256:string;items:(Episode|Ranking)[]};
const days=["2026-11-07","2026-11-14","2026-11-21"];
const obj=(x:unknown):x is Record<string,unknown>=>x!==null&&typeof x==="object"&&!Array.isArray(x);
const int=(x:unknown):x is number=>typeof x==="number"&&Number.isSafeInteger(x)&&x>=0;
const num=(x:unknown):x is number=>typeof x==="number"&&Number.isFinite(x);
const str=(x:unknown):x is string=>typeof x==="string";
const id=(x:unknown):x is string=>str(x)&&/^[a-f0-9]{24}$/.test(x);
export function catalogQuery(q:URLSearchParams){
 const allowed=["view","offset","limit","day","line","direction","kind","episode"];
 for(const k of q.keys())if(!allowed.includes(k)||q.getAll(k).length!==1)throw Error("filter");
 const view=q.get("view")??"episodes",offset=q.get("offset")??"0",limit=q.get("limit")??"25",day=q.get("day")??"",line=q.get("line")??"",direction=q.get("direction")??"",kind=q.get("kind")??"",episode=q.get("episode")??"";
 if(!["episodes","rankings","members"].includes(view)||!/^\d{1,5}$/.test(offset)||Number(offset)>4274||!/^\d{1,2}$/.test(limit)||Number(limit)<1||Number(limit)>50||!["",...days].includes(day)||line.length>32||!["","0","1"].includes(direction)||!["","nominal_long","dual_long"].includes(kind)||view!=="episodes"&&kind||view==="members"&&(!id(episode)||!!day||!!line||!!direction)||view!=="members"&&episode)throw Error("filter");
 const params=new URLSearchParams({offset:String(Number(offset)),limit:String(Number(limit))});for(const [k,v] of [["day",day],["line",line],["direction",direction],["kind",kind]])if(v)params.set(k,v);
 return {view,offset:Number(offset),limit:Number(limit),day,line,direction,kind,episode,params,path:view==="members"?"episodes/"+episode+"/observations":view};
}
export function parseCoverage(x:unknown,day=""):Coverage{
 if(!obj(x)||x.scope!=="all_eligible_intervals_in_selected_days_not_line_filter"||!Array.isArray(x.days)||x.days.some(d=>!days.includes(d))||new Set(x.days).size!==x.days.length||day&&x.days.join(",")!==day||!int(x.intervals)||!int(x.nominal_reference)||x.nominal_reference>x.intervals||x.source_run!=="https://github.com/devfelipenunes/mobi-1565/actions/runs/46161993916")throw Error("coverage");
 return {scope:x.scope,days:x.days,intervals:x.intervals,nominal_reference:x.nominal_reference,source_run:x.source_run} as Coverage;
}
export function parseCatalogPage(x:unknown,q:ReturnType<typeof catalogQuery>):CatalogPage{
 if(!obj(x)||x.schema_version!==2||x.kind!=="historical_investigation_catalog"||x.historical_only!==true||x.collection!==q.view||q.view==="members"||!int(x.total)||x.total>(q.view==="episodes"?1174:528)||x.offset!==q.offset||x.limit!==q.limit||x.has_more!==(q.offset+q.limit<x.total)||!Array.isArray(x.items)||x.items.length!==Math.min(q.limit,Math.max(0,x.total-q.offset))||!str(x.source_run)||!/^https:\/\/github\.com\/devfelipenunes\/mobi-1565\/actions\/runs\/\d+$/.test(x.source_run)||!str(x.snapshot_sha256)||!(/^[a-f0-9]{64}$/).test(x.snapshot_sha256))throw Error("catalog envelope");
 if(x.support_policy!=="R19-history3-stops3")throw Error("support policy");
 const coverage=parseCoverage(x.reference_coverage,q.day);
 const items:(Episode|Ranking)[]=[],seen=new Set<string>();
 for(const c of x.items){
  if(!obj(c)||!str(c.date)||!days.includes(c.date)||!str(c.line)||!c.line||c.line.length>32||(c.direction_id!=="0"&&c.direction_id!=="1")||(q.day&&q.day!==c.date)||(q.line&&q.line!==c.line)||(q.direction&&q.direction!==c.direction_id))throw Error("context");
  const base={date:c.date,line:c.line,direction_id:c.direction_id as "0"|"1"};
  if(q.view==="episodes"){if(!["dual_multistop_review","dual_limited_review","nominal_review","indeterminate"].includes(String(c.support))||!id(c.id)||(c.kind!=="nominal_long"&&c.kind!=="dual_long")||(q.kind&&q.kind!==c.kind)||!int(c.observations)||c.observations<1||!num(c.max_ratio)||c.max_ratio<2||!str(c.start_utc)||!str(c.end_utc)||!Number.isFinite(Date.parse(c.start_utc))||!Number.isFinite(Date.parse(c.end_utc))||Date.parse(c.start_utc)>Date.parse(c.end_utc)||c.state!=="retrospective_component"||seen.has(c.id))throw Error("episode");
   seen.add(c.id);items.push({...base,support:String(c.support),id:c.id,kind:c.kind,observations:c.observations,max_ratio:c.max_ratio,start_utc:c.start_utc,end_utc:c.end_utc});
  }else{const key=base.date+":"+base.line+":"+base.direction_id;if(seen.has(key)||!int(c.eligible_intervals)||c.eligible_intervals<20||!int(c.nominal_long)||!int(c.dual_long)||c.dual_long>c.nominal_long||c.nominal_long>c.eligible_intervals||!num(c.nominal_long_rate)||Math.abs(c.nominal_long_rate-c.nominal_long/c.eligible_intervals)>0.000001)throw Error("ranking");
   seen.add(key);items.push({...base,eligible_intervals:c.eligible_intervals,nominal_long:c.nominal_long,dual_long:c.dual_long,nominal_long_rate:c.nominal_long_rate});
  }
 }
 return {reference_coverage:coverage,support_policy:"R19-history3-stops3",historical_only:true,collection:q.view as View,total:x.total,offset:q.offset,limit:q.limit,has_more:x.has_more as boolean,source_run:x.source_run,snapshot_sha256:x.snapshot_sha256,items};
}
