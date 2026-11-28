"use client";
import {useEffect,useState} from "react";
import {MobilityMap,type MapPoint} from "../components/mobility-map";
import type {CandidatePage} from "../lib/investigation-evidence";
import {parseGeometry} from "../lib/cco-geometry";
import styles from "./workspace.module.css";
export function EvidenceMap({data,selected}:{data:CandidatePage;selected:string|null}){
 const [points,setPoints]=useState<MapPoint[]>([]),[status,setStatus]=useState("Carregando coordenadas…");
 useEffect(()=>{const ctrl=new AbortController();setPoints([]);setStatus("Carregando coordenadas…");const ids=data.items.map(c=>c.id);
 if(!ids.length){setStatus("Nenhuma parada neste filtro.");return;}
 const q=new URLSearchParams({ids:ids.join(","),snapshot:data.snapshot_sha256});
 fetch("/api/cco/geometry?"+q,{signal:AbortSignal.any([ctrl.signal,AbortSignal.timeout(6000)])}).then(async r=>{if(!r.ok)throw Error("geometry");const d=parseGeometry(await r.json(),ids,data.snapshot_sha256);if(d.points.some((p,i)=>p.stop_id!==data.items[i].stop_id))throw Error("stop mismatch");if(!ctrl.signal.aborted){setPoints(d.points);setStatus("Coordenadas GTFS verificadas.");}}).catch(()=>{if(!ctrl.signal.aborted)setStatus("Geometria indisponível. Evidências continuam consultáveis na fila.");});return()=>ctrl.abort();},[data]);
 const visible=selected?points.filter(p=>p.id===selected):points;
 return <section className={styles.card}><h2>Mapa de evidências históricas</h2><p>Paradas do GTFS associado ao catálogo de novembro. Não representa localização atual de veículos.</p><p role="status">{status}</p>{visible.length>0&&<MobilityMap key={selected??"page"} points={visible} fitPoints height={320} description="Coordenadas das paradas com candidatos nesta página; vários candidatos podem compartilhar uma parada."/>}</section>;
}
