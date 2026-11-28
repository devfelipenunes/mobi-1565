"use client";
import { useEffect, useRef, useState } from "react";
import type { Map as MapInstance, GeoJSONSource } from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";

import type {MapPoint} from "../lib/mobility-contract";
export type {MapPoint} from "../lib/mobility-contract";
export function MobilityMap({ points, description = "Demonstração técnica: pontos sintéticos, sem mapa-base ou dados ao vivo.", height=320, fitPoints=false }: {points: readonly MapPoint[]; description?: string; height?:number; fitPoints?:boolean}) {
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<MapInstance | null>(null);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState(false);
  useEffect(() => {
    let active = true;
    let instance: MapInstance | null = null;
    import("maplibre-gl").then(({ Map, NavigationControl }) => {
      if (!active || !container.current) return;
      const configured=process.env.NEXT_PUBLIC_MOBILITY_BASEMAP_STYLE;
      const osm=process.env.NEXT_PUBLIC_MOBILITY_OSM_DEMO==="1";
      const baseStyle=configured?.startsWith("https://")?configured:configured==="off"||osm?undefined:"https://tiles.openfreemap.org/styles/liberty";
      const neutral={version:8 as const,sources:{},layers:[{id:"background",type:"background" as const,paint:{"background-color":"#e6ece8"}}]};
      instance = new Map({container:container.current,center:[-43.25,-22.92],zoom:10,style:baseStyle??(osm?{version:8,sources:{osm:{type:"raster",tiles:["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],tileSize:256,maxzoom:19,attribution:"© <a href=\"https://www.openstreetmap.org/copyright\">OpenStreetMap contributors</a>"}},layers:[{id:"osm",type:"raster",source:"osm"}]}:{version:8,sources:{},layers:[{id:"background",type:"background",paint:{"background-color":"#e6ece8"}}]}), attributionControl:baseStyle||osm?undefined:false});
      map.current=instance;
      instance.addControl(new NavigationControl({showCompass:false}),"top-right");
      const addObservations=()=>{
        if (!active || !instance) return;
        if(instance.getSource("observations"))return;
        instance.addSource("observations",{type:"geojson",data:{type:"FeatureCollection",features:[]}});
        instance.addLayer({id:"observations",type:"circle",source:"observations",paint:{"circle-radius":7,"circle-color":["match",["get","mode"],"bus","#007f78","brt","#b45309","tram","#7250af","bicycle","#2072ad","#007f78"],"circle-stroke-color":"#ffffff","circle-stroke-width":2}});
        setReady(true);
      };
      instance.on("style.load",addObservations);
      instance.on("load",addObservations);
      let fellBack=false;
      instance.on("error",()=>{if(active&&instance&&!instance.getSource("observations")&&!fellBack){fellBack=true;instance.setStyle(neutral);setError(true);}});
    }).catch(()=>{if(active)setError(true);});
    return ()=>{active=false;instance?.remove();map.current=null;};
  },[]);
  useEffect(()=>{
    if (!ready) return;
    const source=map.current?.getSource("observations") as GeoJSONSource|undefined;
    const valid=points.filter(p=>Number.isFinite(p.longitude)&&Math.abs(p.longitude)<=180&&Number.isFinite(p.latitude)&&Math.abs(p.latitude)<=90);
    source?.setData({type:"FeatureCollection",features:valid.map(p=>({type:"Feature",id:p.id,properties:{mode:p.mode??"fixture"},geometry:{type:"Point",coordinates:[p.longitude,p.latitude]}}))});
    if(fitPoints&&valid.length&&map.current){const xs=valid.map(p=>p.longitude),ys=valid.map(p=>p.latitude);map.current.fitBounds([[Math.min(...xs),Math.min(...ys)],[Math.max(...xs),Math.max(...ys)]],{padding:45,maxZoom:14,duration:0});}
  },[ready,points,fitPoints]);
  return <div><div ref={container} style={{height,borderRadius:12}} role="region" aria-label="Mapa técnico de coordenadas" />
    <p>{error?"Mapa-base indisponível; consulte a tabela e as coordenadas da amostra.":description}</p></div>;
}
