import type {MapPoint} from "./mobility-contract.ts";
const object=(v:unknown):v is Record<string,unknown>=>!!v&&typeof v==="object"&&!Array.isArray(v);
const count=(v:unknown):v is number=>typeof v==="number"&&Number.isSafeInteger(v)&&v>=0&&v<=3000;
const date=(v:unknown):v is string=>typeof v==="string"&&Number.isFinite(Date.parse(v))&&/(Z|[+-]\d{2}:\d{2})$/.test(v);
const coord=(v:unknown,b:number):v is number=>typeof v==="number"&&Number.isFinite(v)&&Math.abs(v)<=b;
export type RecentFrame={state:"recent"|"no_match"|"no_recent_observations"|"stale"|"unavailable";checked_at:string;received_at:string|null;total:number|null;recent_total:number|null;matched_total:number|null;points:(MapPoint&{observed_at:string;line:string|null;direction:string|null})[]};
export function parseRecent(x:unknown,line:string,direction:string):RecentFrame{
 if(!object(x)||x.kind!=="gtfs_recent_positions"||x.source!=="gtfs.bus"||x.coverage_verified!==false||x.identity_crosswalk_verified!==false||x.line!==line||x.direction!==direction||x.max_age_seconds!==180||!date(x.checked_at)||(x.received_at!==null&&!date(x.received_at))||!Array.isArray(x.points)||x.points.length>3000||!["recent","no_match","no_recent_observations","stale","unavailable"].includes(String(x.state)))throw Error("recent envelope");
 const state=x.state as RecentFrame["state"],received=x.received_at as string|null,checked=Date.parse(x.checked_at);
 if(received&&Date.parse(received)>checked)throw Error("future receipt");
 const available=state==="recent"||state==="no_match";
 if(available){if(!received||checked-Date.parse(received)>180000||!count(x.total)||!count(x.recent_total)||!count(x.matched_total)||x.recent_total===0||x.total>x.recent_total||x.matched_total>x.recent_total||x.total!==x.points.length||(state==="recent")!==Boolean(x.total)||(line||direction)&&x.total>x.matched_total||!line&&!direction&&x.total!==x.recent_total)throw Error("recent counts");}
 else if(x.total!==null||x.recent_total!==null||x.matched_total!==null||x.points.length)throw Error("unavailable counts");
 const points=x.points.map((p,i)=>{if(!object(p)||Object.keys(p).sort().join(",")!=="direction,id,latitude,line,longitude,observed_at"||p.id!=="recent-"+i||!coord(p.longitude,180)||!coord(p.latitude,90)||!date(p.observed_at)||!received||Date.parse(p.observed_at)>Date.parse(received)||checked-Date.parse(p.observed_at)>180000||!(p.line===null&&p.direction===null||typeof p.line==="string"&&p.line.length>0&&p.line.length<=32&&["0","1"].includes(String(p.direction))&&typeof p.direction==="string")||(line&&p.line!==line)||(direction&&p.direction!==direction))throw Error("recent point");return {id:p.id,longitude:p.longitude,latitude:p.latitude,mode:"bus" as const,observed_at:p.observed_at,line:p.line as string|null,direction:p.direction as string|null};});
 return {state,checked_at:x.checked_at,received_at:received,total:x.total as number|null,recent_total:x.recent_total as number|null,matched_total:x.matched_total as number|null,points};
}
export function visibleRecent(frame:RecentFrame|null,now:number){if(!frame||frame.state!=="recent"||!frame.received_at||now-Date.parse(frame.received_at)>180000||Date.parse(frame.checked_at)-now>30000)return [];return frame.points.filter(p=>now-Date.parse(p.observed_at)<=180000);}
