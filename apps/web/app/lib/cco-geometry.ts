import type {MapPoint} from "./mobility-contract";
const hash=(x:unknown):x is string=>typeof x==="string"&&/^[a-f0-9]{64}$/.test(x);
const coord=(x:unknown,max:number):x is number=>typeof x==="number"&&Number.isFinite(x)&&Math.abs(x)<=max;
export const GTFS_HASH="a99f925460e7628b6eeecb9952430542c06b3e2800afa8ba7f9765fd2e6f26f1";
export function parseGeometry(x:unknown,ids:string[],snapshot:string):{points:(MapPoint&{stop_id:string})[];gtfs_sha256:string;geometry_sha256:string;catalog_sha256:string;historical_only:true;kind:"gtfs_stop_geometry"}{
 if(!x||typeof x!=="object")throw Error("geometry");
 const d=x as Record<string,unknown>;
 if(d.historical_only!==true||d.kind!=="gtfs_stop_geometry"||d.catalog_sha256!==snapshot||d.gtfs_sha256!==GTFS_HASH||!hash(d.geometry_sha256)||!Array.isArray(d.points)||d.points.length!==ids.length)throw Error("geometry envelope");
 const points=d.points.map((raw,i)=>{if(!raw||typeof raw!=="object")throw Error("point");const p=raw as Record<string,unknown>;if(p.id!==ids[i]||typeof p.stop_id!=="string"||!p.stop_id||!coord(p.longitude,180)||!coord(p.latitude,90))throw Error("point");return {id:ids[i],stop_id:p.stop_id,longitude:p.longitude,latitude:p.latitude};});
 return {historical_only:true,kind:"gtfs_stop_geometry",catalog_sha256:snapshot,gtfs_sha256:GTFS_HASH,geometry_sha256:d.geometry_sha256,points};
}

export type StopSummary={historical_only:true;kind:"gtfs_stop_summary";catalog_sha256:string;gtfs_sha256:string;geometry_sha256:string;day:string;line:string;direction:string;dual_only:boolean;total:number;points:(MapPoint&{observation_count:number})[]};
export function parseStopSummary(x:unknown,filter:{snapshot:string;day:string;line:string;direction:string;dual:boolean}):StopSummary{
 if(!x||typeof x!=="object")throw Error("summary");
 const d=x as Record<string,unknown>;
 if(d.kind!=="gtfs_stop_summary"||d.historical_only!==true||d.catalog_sha256!==filter.snapshot||d.gtfs_sha256!==GTFS_HASH||!hash(d.geometry_sha256)||d.day!==filter.day||d.line!==filter.line||d.direction!==filter.direction||d.dual_only!==filter.dual||typeof d.total!=="number"||!Number.isSafeInteger(d.total)||d.total<0||d.total>4274||!Array.isArray(d.points)||d.points.length>1728)throw Error("summary envelope");
 const ids=new Set<string>();let sum=0;
 const points=d.points.map(raw=>{if(!raw||typeof raw!=="object")throw Error("stop");const p=raw as Record<string,unknown>;if(typeof p.id!=="string"||!p.id||p.id.length>128||ids.has(p.id)||!coord(p.longitude,180)||!coord(p.latitude,90)||typeof p.observation_count!=="number"||!Number.isSafeInteger(p.observation_count)||p.observation_count<1)throw Error("stop");ids.add(p.id);sum+=p.observation_count;return {id:p.id,longitude:p.longitude,latitude:p.latitude,observation_count:p.observation_count};});
 if(sum!==d.total)throw Error("summary total");
 return {...d,points} as StopSummary;
}
