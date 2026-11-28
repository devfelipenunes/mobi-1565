"use client";
import {useEffect,useState} from "react";
import {MobilityMap} from "../components/mobility-map";
import type {CandidatePage} from "../lib/investigation-evidence";
import {parseStopSummary,type StopSummary} from "../lib/cco-geometry";
import styles from "./workspace.module.css";
const fmt=(n:number)=>n.toLocaleString("pt-BR");
export function EvidenceMap({data,selected,day,line,direction,dual}:{data:CandidatePage;selected:string|null;day:string;line:string;direction:string;dual:boolean}){
 const [summary,setSummary]=useState<StopSummary|null>(null),[status,setStatus]=useState("Carregando coordenadas…"),[focus,setFocus]=useState(false);
 const snapshot=data.snapshot_sha256,total=data.total;
 useEffect(()=>{const ctrl=new AbortController();setSummary(null);setStatus("Carregando coordenadas…");setFocus(false);
 const q=new URLSearchParams({snapshot,day,line,direction,dual_only:String(dual)});
 fetch("/api/cco/geometry-summary?"+q,{signal:AbortSignal.any([ctrl.signal,AbortSignal.timeout(6000)])}).then(async r=>{if(!r.ok)throw Error("geometry");const s=parseStopSummary(await r.json(),{snapshot,day,line,direction,dual});if(s.total!==total)throw Error("count mismatch");if(!ctrl.signal.aborted){setSummary(s);setStatus(s.points.length?"Coordenadas GTFS verificadas.":"Nenhuma parada neste filtro.");}}).catch(()=>{if(!ctrl.signal.aborted)setStatus("Geometria indisponível. Evidências continuam consultáveis na fila.");});return()=>ctrl.abort();},[snapshot,day,line,direction,dual,total]);
 const stop=data.items.find(c=>c.id===selected)?.stop_id,visible=summary?.points.filter(p=>!focus||!stop||p.id===stop)??[];
 return <section className={styles.mapCard}><div className={styles.cardHead}><h2>Mapa de evidências históricas</h2><span>{summary?fmt(summary.points.length)+" paradas · "+fmt(summary.total)+" observações":"Paradas GTFS · novembro"}</span></div><div className={styles.mapBody}>{visible.length>0?<MobilityMap key={focus&&stop?stop:"all"} points={visible} fitPoints height={480} description="Todas as paradas com candidatos no filtro, agrupadas por parada; tamanho indica quantidade de observações, não gravidade. Não são posições atuais de veículos."/>:<div className={styles.emptyMap}>{status}</div>}</div><div className={styles.mapFooter}><span><i/> Paradas com candidatos históricos</span>{stop&&<button onClick={()=>setFocus(x=>!x)}>{focus?"Mostrar todas as paradas":"Focar parada selecionada"}</button>}<span role="status">{status}</span></div></section>;
}
