export type ContextDay={date:string;intervals:number;nominal:number;nominalLong:number;dualComparable:number;dualLong:number;components:number;comparableSupply:number;scheduledSupply:number};
export type Context={kind:"historical_context";days:ContextDay[];source:string;window_minutes:90};
const obj=(x:unknown):x is Record<string,unknown>=>!!x&&typeof x==="object"&&!Array.isArray(x);
const count=(x:unknown):number=>{if(typeof x!=="number"||!Number.isSafeInteger(x)||x<0)throw Error("count");return x;};
export function parseContext(v:unknown):Context{
 if(!obj(v)||v.kind!=="historical_research_evidence"||v.schema_version!==1||v.window_minutes!==90||!Array.isArray(v.days)||v.days.length!==3||!Array.isArray(v.source_runs)||!v.source_runs.includes("https://github.com/devfelipenunes/mobi-1565/actions/runs/46161993916"))throw Error("scope");
 const days=v.days.map((d:unknown):ContextDay=>{
 if(!obj(d)||typeof d.date!=="string"||!["2026-11-07","2026-11-14","2026-11-21"].includes(d.date)||!obj(d.nominal_reference)||!obj(d.dual_reference)||!obj(d.episodes)||!obj(d.episodes.long)||!obj(d.episodes.dual)||!obj(d.supply)||!obj(d.supply.counts))throw Error("day");
 const intervals=count(d.intervals),nominal=count(d.nominal_reference.valid),nominalLong=count(d.episodes.long.raw_observations),dualComparable=Object.values(d.dual_reference).reduce<number>((a,b)=>a+count(b),0),dualLong=count(d.dual_reference.nominal_1_historical_1??0),components=count(d.episodes.dual.candidate_components),comparableSupply=count(d.supply.counts.comparable_groups),scheduledSupply=count(d.supply.counts.scheduled_groups);
 if(nominal>intervals||nominalLong>nominal||dualComparable>nominal||dualLong>dualComparable||dualLong>nominalLong||components>dualLong||comparableSupply>scheduledSupply)throw Error("denominator");
 return {date:d.date,intervals,nominal,nominalLong,dualComparable,dualLong,components,comparableSupply,scheduledSupply};});
 if(new Set(days.map(d=>d.date)).size!==3)throw Error("duplicate day");
 return {kind:"historical_context",window_minutes:90,days,source:"https://github.com/devfelipenunes/mobi-1565/actions/runs/46161993916"};
}
export function contextTotals(days:ContextDay[]){return days.reduce((a,d)=>({intervals:a.intervals+d.intervals,nominal:a.nominal+d.nominal,nominalLong:a.nominalLong+d.nominalLong,dualComparable:a.dualComparable+d.dualComparable,dualLong:a.dualLong+d.dualLong,components:a.components+d.components,comparableSupply:a.comparableSupply+d.comparableSupply,scheduledSupply:a.scheduledSupply+d.scheduledSupply}),{intervals:0,nominal:0,nominalLong:0,dualComparable:0,dualLong:0,components:0,comparableSupply:0,scheduledSupply:0});}
