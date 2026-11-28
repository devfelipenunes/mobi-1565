"use client";
import {useEffect,useRef,useState} from "react";
import type {Map as MapInstance,GeoJSONSource} from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import {loadLocalBasemap,localBasemapSource} from "../lib/cco-local-basemap";
import type {MapPoint} from "../lib/mobility-contract";
export type {MapPoint} from "../lib/mobility-contract";
export type DisplayLine={id:string;coordinates:[number,number][]};
const lineGeo=(lines:readonly DisplayLine[])=>({type:"FeatureCollection" as const,features:lines.map(p=>({type:"Feature" as const,id:p.id,properties:{},geometry:{type:"LineString" as const,coordinates:p.coordinates}}))});
const validPoints=(points:readonly MapPoint[])=>points.filter(p=>Number.isFinite(p.longitude)&&Math.abs(p.longitude)<=180&&Number.isFinite(p.latitude)&&Math.abs(p.latitude)<=90);
const geo=(points:readonly MapPoint[])=>({type:"FeatureCollection" as const,features:validPoints(points).map(p=>({type:"Feature" as const,id:p.id,properties:{sid:String(p.id),mode:p.mode??"fixture",observations:p.observation_count??0},geometry:{type:"Point" as const,coordinates:[p.longitude,p.latitude]}}))});
const colors:Record<string,string>={bus:"#1351B4",brt:"#b45309",tram:"#7250af",bicycle:"#2072ad",fixture:"#007f78"};
function Coordinates({points,lines}:{points:readonly MapPoint[];lines:readonly DisplayLine[]}){
 const valid=validPoints(points),xs=valid.map(p=>p.longitude),ys=valid.map(p=>p.latitude);for(const l of lines)for(const [x,y] of l.coordinates){xs.push(x);ys.push(y);}
 const minX=Math.min(-43.72,...xs),maxX=Math.max(-43.15,...xs),minY=Math.min(-23.02,...ys),maxY=Math.max(-22.77,...ys);
 return <svg viewBox="0 0 640 300" role="img" aria-label="Distribuição aproximada das coordenadas, sem mapa-base" style={{width:"100%",height:"100%",background:"#e6ece8"}}>{[60,120,180,240].map(y=><path key={y} d={`M 0 ${y} H 640`} stroke="#c2ceca"/>)}{[128,256,384,512].map(x=><path key={x} d={`M ${x} 0 V 300`} stroke="#c2ceca"/>)}{lines.map(l=><polyline key={l.id} points={l.coordinates.map(([x,y])=>[20+(x-minX)/(maxX-minX)*600,280-(y-minY)/(maxY-minY)*260].join(",")).join(" ")} fill="none" stroke="#527591" strokeWidth="0.7" opacity=".6"/>)}{valid.map(p=><circle key={p.id} cx={20+(p.longitude-minX)/(maxX-minX)*600} cy={280-(p.latitude-minY)/(maxY-minY)*260} r={p.observation_count?Math.min(10,2+Math.sqrt(p.observation_count)):5} fill={p.observation_count?"#bd641e":colors[p.mode??"fixture"]} stroke="white"/>)}</svg>;
}
const EMPTY_LINES:readonly DisplayLine[]=[];
export function MobilityMap({points,description="Demonstração técnica de coordenadas.",height=320,fitPoints=false,lines=EMPTY_LINES,onPointSelect,focusPoint,intro=false,focusLines}:{intro?:boolean;focusLines?:readonly string[];points:readonly MapPoint[];description?:string;height?:number;fitPoints?:boolean;lines?:readonly DisplayLine[];onPointSelect?:(id:string)=>void;focusPoint?:MapPoint}){
 const container=useRef<HTMLDivElement>(null),map=useRef<MapInstance|null>(null),latest=useRef(points),latestLines=useRef(lines),firstFit=useRef(false);
 const pulseStart=useRef<()=>void>(()=>{});const pointUpdate=useRef<()=>void>(()=>{});const selectRef=useRef(onPointSelect);selectRef.current=onPointSelect;
 const [state,setState]=useState<"loading"|"ready"|"fallback">("loading"),[baseError,setBaseError]=useState(false),[mapBase,setMapBase]=useState("loading"),[rendered,setRendered]=useState(0);
 latest.current=points;latestLines.current=lines;
 useEffect(()=>{
  let active=true,instance:MapInstance|null=null,failed=false,timeout:ReturnType<typeof setTimeout>|undefined;
  const neutral={version:8 as const,sources:{},layers:[{id:"background",type:"background" as const,paint:{"background-color":"#e6ece8"}}]};
  const fail=()=>{if(!active||failed)return;failed=true;setState("fallback");instance?.remove();map.current=null;};
  timeout=setTimeout(fail,12000);
  import("maplibre-gl").then(async ({Map,NavigationControl,Popup,setWorkerUrl})=>{
   if(!active||failed||!container.current)return;
   // Explicit same-origin worker and sibling modules bypass bundler worker URL rewriting.
   setWorkerUrl(new URL("/maplibre/maplibre-gl-worker.mjs",window.location.origin).href);
   const configured=process.env.NEXT_PUBLIC_MOBILITY_BASEMAP_STYLE,osm=process.env.NEXT_PUBLIC_MOBILITY_OSM_DEMO==="1";
   const baseStyle=configured?.startsWith("https://")?configured:undefined;
   let offline:Awaited<ReturnType<typeof loadLocalBasemap>>|null=null;
   if(configured!=="off"&&!baseStyle&&!osm){try{offline=await loadLocalBasemap();}catch{if(active)setBaseError(true);}}
   if(!active||failed||!container.current)return;
   setMapBase(baseStyle||osm?"external":offline?"local":"neutral");
   instance=new Map({container:container.current,center:[-43.25,-22.92],zoom:10,style:baseStyle??(osm?{version:8,sources:{osm:{type:"raster",tiles:["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],tileSize:256,maxzoom:19,attribution:"© <a href=\"https://www.openstreetmap.org/copyright\">OpenStreetMap contributors</a>"}},layers:[{id:"osm",type:"raster",source:"osm"}]}:offline??neutral),attributionControl:undefined});
   map.current=instance;instance.addControl(new NavigationControl({showCompass:false}),"top-right");
   const add=()=>{if(!active||failed||!instance||instance.getSource("observations"))return;instance.addSource("network",{type:"geojson",data:lineGeo(latestLines.current)});const few=latestLines.current.length>0&&latestLines.current.length<=6;if(few)instance.addLayer({id:"network-casing",type:"line",source:"network",layout:{"line-cap":"round","line-join":"round"},paint:{"line-color":"#ffffff","line-width":8,"line-opacity":0.9}});instance.addLayer({id:"network",type:"line",source:"network",layout:{"line-cap":"round","line-join":"round"},paint:few?{"line-color":"#1351B4","line-width":4.5,"line-opacity":1}:{"line-color":"#5B7FA6","line-width":["interpolate",["linear"],["zoom"],9,0.5,12,1.2,15,2.4],"line-opacity":["interpolate",["linear"],["zoom"],9,0.28,13,0.5]}});instance.addSource("observations",{type:"geojson",data:geo(latest.current)});instance.addLayer({id:"obs-pulse",type:"circle",source:"observations",filter:[">=",["get","observations"],7],paint:{"circle-radius":10,"circle-color":"#E5484D","circle-opacity":0.25,"circle-stroke-width":0}});instance.addLayer({id:"observations",type:"circle",source:"observations",layout:{"circle-sort-key":["get","observations"]},paint:{"circle-radius":["case",[">",["get","observations"],0],["step",["get","observations"],3.2,2,4.2,4,5.8,7,8],3.4],"circle-color":["case",[">",["get","observations"],0],["step",["get","observations"],"#9AA0AA",2,"#D4A017",4,"#F2803A",7,"#E5484D"],["match",["get","mode"],"bus",colors.bus,"brt",colors.brt,"tram",colors.tram,"bicycle",colors.bicycle,colors.fixture]],"circle-stroke-color":"#ffffff","circle-stroke-width":1}});
    const valid=validPoints(latest.current);if(fitPoints&&!firstFit.current&&(valid.length||latestLines.current.length)){firstFit.current=true;const xs=valid.map(p=>p.longitude),ys=valid.map(p=>p.latitude);for(const l of latestLines.current)for(const [x,y] of l.coordinates){xs.push(x);ys.push(y);}instance.fitBounds([[Math.min(...xs),Math.min(...ys)],[Math.max(...xs),Math.max(...ys)]],{padding:45,maxZoom:14,duration:intro&&!window.matchMedia("(prefers-reduced-motion: reduce)").matches?600:0});}
   };
   instance.on("style.load",add);instance.on("load",add);
   instance.on("click","observations",e=>{const fs=e.features??[];const hit=fs.find(f=>Number(f.properties?.observations??0)>0)??fs[0];const id=hit?.properties?.sid??hit?.id;if(id!==undefined)selectRef.current?.(String(id));});
   const tip=new Popup({closeButton:false,closeOnClick:false,offset:12,className:"ri-tip",maxWidth:"240px"});
   instance.on("mouseenter","observations",()=>{if(selectRef.current&&instance)instance.getCanvas().style.cursor="pointer";});instance.on("mouseleave","observations",()=>{if(instance)instance.getCanvas().style.cursor="";tip.remove();});
   instance.on("mousemove","observations",e=>{const fs=e.features??[];const f=fs.find(x=>Number(x.properties?.observations??0)>0)??fs[0];if(!f||!instance)return;const n=Number(f.properties?.observations??0);if(!(n>0)){tip.remove();return;}const lv=n>=7?["Muito alta","#E5484D"]:n>=4?["Alta","#D9661F"]:n>=2?["Média","#B08200"]:["Baixa","#6B7280"];const box=document.createElement("div"),h=document.createElement("b"),p=document.createElement("span"),k=document.createElement("small");h.textContent="Concentração "+lv[0].toLowerCase();h.style.color=lv[1];p.textContent=n+(n===1?" observação":" observações")+" · parada "+String(f.properties?.sid??f.id??"");k.textContent=selectRef.current?"Clique para ver o detalhe":"";box.append(h,p,k);tip.setLngLat(e.lngLat).setDOMContent(box).addTo(instance);});
   // Animated paint changes can prevent MapLibre's idle event indefinitely.
   // Sample once after actual source data becomes ready, not every animation frame.
   let pointsDirty=true;
   pointUpdate.current=()=>{pointsDirty=true;};
   const refreshRendered=()=>{if(!active||failed||!instance?.getLayer("observations"))return;
     const count=instance.queryRenderedFeatures({layers:["observations"]}).length;setRendered(count);
     if(count>0||!latest.current.length){clearTimeout(timeout);setState("ready");pulseStart.current();}
   };
   instance.on("sourcedata",e=>{if(e.sourceId==="observations"&&e.isSourceLoaded)pointsDirty=true;});
   instance.on("moveend",()=>{pointsDirty=true;});
   instance.on("render",()=>{if(!pointsDirty||!active||failed||!instance?.getSource("observations")||!instance.isSourceLoaded("observations"))return;pointsDirty=false;refreshRendered();});
   instance.on("idle",refreshRendered);
   let recovered=false;
   instance.on("error",(e)=>{if(!active||failed||!instance)return;if(/worker|webgl/i.test(String(e.error))){fail();return;}if(!recovered){recovered=true;if(baseStyle||osm){loadLocalBasemap().then(style=>{if(active&&!failed&&instance){setMapBase("local");instance.setStyle(style);}}).catch(()=>{if(active&&!failed&&instance){setBaseError(true);setMapBase("neutral");instance.setStyle(neutral);}});}else{setBaseError(true);setMapBase("neutral");instance.setStyle(neutral);}}});
  }).catch(fail);
  let raf=0;const hasPulse=()=>latest.current.some(p=>(p.observation_count??0)>=7);const pulse=(t:number)=>{if(!active||failed||!hasPulse()){raf=0;return;}if(instance?.getLayer("obs-pulse")){const k=(t%1800)/1800;instance.setPaintProperty("obs-pulse","circle-radius",9+k*14);instance.setPaintProperty("obs-pulse","circle-opacity",0.35*(1-k));}raf=requestAnimationFrame(pulse);};pulseStart.current=()=>{if(active&&!failed&&!raf&&hasPulse()&&!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches)raf=requestAnimationFrame(pulse);};
  return()=>{active=false;pointUpdate.current=()=>{};pulseStart.current=()=>{};cancelAnimationFrame(raf);clearTimeout(timeout);if(!failed)instance?.remove();map.current=null;};
 },[fitPoints]);
 useEffect(()=>{const source=map.current?.getSource("observations") as GeoJSONSource|undefined;if(source){pointUpdate.current();source.setData(geo(points));pulseStart.current();}},[points]);
 useEffect(()=>{const source=map.current?.getSource("network") as GeoJSONSource|undefined;source?.setData(lineGeo(lines));},[lines]);
 useEffect(()=>{if(state==="ready"&&focusPoint)map.current?.easeTo({center:[focusPoint.longitude,focusPoint.latitude],zoom:13.5,duration:window.matchMedia("(prefers-reduced-motion: reduce)").matches?0:700});},[state,focusPoint?.longitude,focusPoint?.latitude]);
 const focusPop=useRef<import("maplibre-gl").Popup|null>(null);const focusKey=focusLines?.join("|")??"";
 useEffect(()=>{focusPop.current?.remove();focusPop.current=null;if(state!=="ready"||!focusPoint||!map.current||!focusLines?.length)return;const el=document.createElement("div");focusLines.forEach((t,i)=>{const d=document.createElement(i===0?"b":"div");d.textContent=t;el.appendChild(d);});let alive=true;const m=map.current,ll:[number,number]=[focusPoint.longitude,focusPoint.latitude];import("maplibre-gl").then(({Popup})=>{if(!alive)return;focusPop.current=new Popup({closeButton:true,closeOnClick:false,offset:14,className:"ri-tip ri-focus",maxWidth:"260px"}).setLngLat(ll).setDOMContent(el).addTo(m);});return()=>{alive=false;focusPop.current?.remove();focusPop.current=null;};},[state,focusPoint?.longitude,focusPoint?.latitude,focusKey]);
 return <div data-testid="mobility-map" data-map-state={state} data-map-base={mapBase} data-rendered-points={rendered} data-network-lines={lines.length}>
  <div style={{height,borderRadius:12,position:"relative",overflow:"hidden"}}><div ref={container} style={{position:"absolute",inset:0,visibility:state==="ready"?"visible":"hidden"}} role="region" aria-label="Mapa técnico de coordenadas" />{state!=="ready"&&<Coordinates points={points} lines={lines}/>}</div>
  <p>{state==="fallback"?"Mapa interativo indisponível. Coordenadas em representação simplificada, sem mapa-base.":state==="loading"?"Carregando mapa interativo; coordenadas já disponíveis.":baseError?"Mapa-base indisponível. Pontos exibidos sem cartografia.":description}{state==="ready"&&mapBase==="local"&&<> · <a href={localBasemapSource}>Cartografia local de referência</a> · <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a></>}</p>
 </div>;
}
