import type {StyleSpecification} from "maplibre-gl";
type Coordinate=[number,number];
const fields=["terra","verde","agua","vias"] as const;
const attribution='© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> (ODbL)';
export const localBasemapSource="https://github.com/devfelipenunes/mobi-1565/blob/bf0ccb2109c8f08c44b980c134a4c80e94acc868/prototipo/rio-integra/base.json";
export function localBasemap(value:unknown):StyleSpecification{
 if(!value||typeof value!=="object")throw Error("base");
 const d=value as Record<string,unknown>;
 let vertices=0;
 type BasemapFeature={type:"Feature";properties:{kind:typeof fields[number]};geometry:{type:"LineString";coordinates:Coordinate[]}|{type:"Polygon";coordinates:Coordinate[][]}};
 const features=fields.flatMap<BasemapFeature>(kind=>{const paths=d[kind];if(!Array.isArray(paths)||paths.length>100000)throw Error("base paths");
 return paths.flatMap<BasemapFeature>((raw:unknown)=>{if(!Array.isArray(raw)||raw.length%2||raw.length>200000)throw Error("base path");const coords:Coordinate[]=[];for(let i=0;i<raw.length;i+=2){const x=raw[i],y=raw[i+1];if(typeof x!=="number"||typeof y!=="number"||!Number.isFinite(x)||!Number.isFinite(y)||Math.abs(x)>180||Math.abs(y)>90)throw Error("base coordinate");coords.push([x,y]);}
 vertices+=coords.length;if(vertices>250000)throw Error("base size");if(kind==="vias"){return coords.length>=2?[{type:"Feature",properties:{kind},geometry:{type:"LineString",coordinates:coords}}]:[];}
 if(coords.length<3)return [];const first=coords[0],last=coords[coords.length-1];if(first[0]!==last[0]||first[1]!==last[1])coords.push(first);if(coords.length<4)return [];
 return [{type:"Feature",properties:{kind},geometry:{type:"Polygon",coordinates:[coords]}}];
 });});
 if(!features.some(f=>f.properties.kind==="terra"))throw Error("base land");
 return {version:8,sources:{local:{type:"geojson",data:{type:"FeatureCollection",features},attribution}},layers:[
 {id:"background",type:"background",paint:{"background-color":"#C7DFF0"}},
 {id:"local-land",type:"fill",source:"local",filter:["==",["get","kind"],"terra"],paint:{"fill-color":"#F6F3EC"}},
 {id:"local-green",type:"fill",source:"local",filter:["==",["get","kind"],"verde"],paint:{"fill-color":"#DDEBD5","fill-outline-color":"#A6D49A"}},
 {id:"local-water",type:"fill",source:"local",filter:["==",["get","kind"],"agua"],paint:{"fill-color":"#C7DFF0"}},
 {id:"local-road-edge",type:"line",source:"local",filter:["==",["get","kind"],"vias"],layout:{"line-cap":"round","line-join":"round"},paint:{"line-color":"#E8D3A4","line-width":["interpolate",["linear"],["zoom"],9,1,14,3.6],"line-opacity":0.8}},
 {id:"local-road",type:"line",source:"local",filter:["==",["get","kind"],"vias"],layout:{"line-cap":"round","line-join":"round"},paint:{"line-color":"#F3E6C4","line-width":["interpolate",["linear"],["zoom"],9,0.6,14,2.4]}}
 ]} as StyleSpecification;
}
let pending:Promise<StyleSpecification>|null=null;
export function loadLocalBasemap(){if(!pending){pending=fetch("/cco/base.json",{signal:AbortSignal.timeout(6500)}).then(async r=>{if(!r.ok)throw Error("base fetch");const s=await r.text();if(s.length>1500000)throw Error("base bytes");return localBasemap(JSON.parse(s));}).catch(e=>{pending=null;throw e;});}return pending;}
