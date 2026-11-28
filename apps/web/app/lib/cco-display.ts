import type {MapPoint} from "./mobility-contract";
export type DisplayLine={id:string;coordinates:[number,number][]};
export type Network={features:DisplayLine[];total:number;route_count:number;source_run:string};
export type Positions={points:MapPoint[];total:number;available_at:string;source_run:string;frame:number;frame_count:number};
const hash=(x:unknown)=>typeof x==="string"&&/^[a-f0-9]{64}$/.test(x);
const coord=(x:unknown,max:number):x is number=>typeof x==="number"&&Number.isFinite(x)&&Math.abs(x)<=max;
const obj=(x:unknown):x is Record<string,unknown>=>!!x&&typeof x==="object"&&!Array.isArray(x);
const source="https://github.com/devfelipenunes/mobi-1565/actions/runs/46167991571";
export function parseNetwork(x:unknown,line:string,direction:string):Network{
 if(!obj(x)||x.kind!=="gtfs_display_network"||x.static!==true||x.source_run!==source||!hash(x.snapshot_sha256)||x.line!==line||x.direction!==direction||x.route_count!==494||!Array.isArray(x.features)||x.features.length>961||x.total!==x.features.length)throw Error("network");
 const ids=new Set<string>();const features=x.features.map(f=>{if(!obj(f)||typeof f.id!=="string"||ids.has(f.id)||!Array.isArray(f.coordinates)||f.coordinates.length<2||f.coordinates.length>64)throw Error("line");ids.add(f.id);const coordinates=f.coordinates.map(p=>{if(!Array.isArray(p)||p.length!==2||!coord(p[0],180)||!coord(p[1],90))throw Error("coordinate");return [p[0],p[1]] as [number,number]});return {id:f.id,coordinates};});return {features,total:features.length,route_count:494,source_run:source};
}
export function parsePositions(x:unknown,frame:number,line:string):Positions{
 if(!obj(x)||x.kind!=="historical_receipt_positions"||x.historical_only!==true||x.source_run!==source||!hash(x.snapshot_sha256)||x.line!==line||x.frame!==frame||x.frame_count!==18||x.day!=="2026-11-21"||typeof x.available_at!=="string"||Date.parse(x.available_at)!==Date.UTC(2026,10,21,13,1+5*frame)||!Array.isArray(x.points)||x.points.length>2790||x.total!==x.points.length)throw Error("positions");
 const ids=new Set<string>();const points=x.points.map(p=>{if(!obj(p)||typeof p.id!=="string"||ids.has(p.id)||!coord(p.longitude,180)||!coord(p.latitude,90)||p.mode!==undefined&&!["bus","brt","tram"].includes(String(p.mode)))throw Error("point");ids.add(p.id);return {id:p.id,longitude:p.longitude,latitude:p.latitude,...(p.mode?{mode:p.mode as MapPoint["mode"]}:{})};});return {points,total:points.length,available_at:x.available_at,source_run:source,frame,frame_count:18};
}
