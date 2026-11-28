import type {MapPoint} from "./mobility-contract.ts";
const object=(v:unknown):v is Record<string,unknown>=>!!v&&typeof v==="object"&&!Array.isArray(v);
const date=(v:unknown):v is string=>typeof v==="string"&&Number.isFinite(Date.parse(v))&&/(Z|[+-]\d{2}:\d{2})$/.test(v);
const coord=(v:unknown,b:number):v is number=>typeof v==="number"&&Number.isFinite(v)&&Math.abs(v)<=b;
export type RecentFrame={kind:"gtfs_recent_display";source:"gtfs.bus";coverage_verified:false;line_filter_supported:false;state:"recent"|"no_recent_observations"|"stale"|"unavailable"|"rate_limited";checked_at:string;received_at:string|null;max_age_seconds:180;total:number|null;points:(MapPoint&{observed_at:string})[]};
export function parseRecent(x:unknown):RecentFrame{
 if(!object(x)||x.kind!=="gtfs_recent_display"||x.source!=="gtfs.bus"||x.coverage_verified!==false||x.line_filter_supported!==false||x.max_age_seconds!==180||!date(x.checked_at)||(x.received_at!==null&&!date(x.received_at))||!Array.isArray(x.points)||x.points.length>3000||!["recent","no_recent_observations","stale","unavailable","rate_limited"].includes(String(x.state)))throw Error("recent envelope");
 const state=x.state as RecentFrame["state"],checked=Date.parse(x.checked_at),received=x.received_at as string|null;
 if(received&&Date.parse(received)>checked)throw Error("receipt");
 if(state==="recent"){if(!received||checked-Date.parse(received)>180000||!x.points.length||x.total!==x.points.length)throw Error("recent counts");}
 else if(x.total!==null||x.points.length)throw Error("unavailable counts");
 const points=x.points.map((p,i)=>{if(!object(p)||Object.keys(p).sort().join(",")!=="id,latitude,longitude,observed_at"||p.id!=="recent-"+i||!coord(p.longitude,180)||!coord(p.latitude,90)||!date(p.observed_at)||!received||Date.parse(p.observed_at)>Date.parse(received)||checked-Date.parse(p.observed_at)>180000)throw Error("point");return {id:p.id,latitude:p.latitude,longitude:p.longitude,observed_at:p.observed_at};});
 return {kind:"gtfs_recent_display",source:"gtfs.bus",coverage_verified:false,line_filter_supported:false,state,checked_at:x.checked_at,received_at:received,max_age_seconds:180,total:x.total as number|null,points};
}
export function visibleRecent(d:RecentFrame|null,now:number){if(!d||d.state!=="recent"||!d.received_at||now-Date.parse(d.received_at)>180000||Date.parse(d.checked_at)-now>30000)return [];return d.points.filter(p=>now-Date.parse(p.observed_at)<=180000).map(p=>({...p,mode:"bus" as const}));}
