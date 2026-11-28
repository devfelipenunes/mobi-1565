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
