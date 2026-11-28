"use client";
import {useState} from "react";
import {MobilityMap} from "../components/mobility-map";
import {useHistoricalFrame} from "./historical-frame-controls";
import {replayGeoFrame} from "../lib/backend-first";
import type {Resolution} from "../lib/historical-frame-cache";
export function ReplayGeography({minute,clock,initialLine=""}:{minute:number;clock:string;initialLine?:string}){
 const [enabled,setEnabled]=useState(false),[line,setLine]=useState(initialLine),[input,setInput]=useState(initialLine),[resolution,setResolution]=useState<Resolution>(5);
 const frame=resolution===1?minute:replayGeoFrame(minute);
 const {positions:shown,error,ready}=useHistoricalFrame(enabled,line,frame,clock,resolution);
 return <section className="panel"><h2>Posições históricas sincronizadas</h2><p>Quadros independentes de um ou cinco minutos, sem interpolação, sem trajetória individual ou frota ativa.</p><label><input type="checkbox" checked={enabled} onChange={e=>setEnabled(e.target.checked)}/> Mostrar mapa do replay</label>{enabled&&<><label>Resolução <select aria-label="Resolução GPS do replay" value={resolution} onChange={e=>setResolution(Number(e.target.value) as Resolution)}><option value={5}>5 minutos · 18 quadros</option><option value={1}>1 minuto · 90 quadros</option></select></label>{error&&resolution===1&&<button onClick={()=>setResolution(5)}>Usar 5 minutos</button>}<label>Filtrar código da linha <input maxLength={32} value={input} onChange={e=>setInput(e.target.value)}/></label><button onClick={()=>setLine(input.trim())}>Aplicar</button>{shown?<><p>{shown.total.toLocaleString("pt-BR")} posições observadas · quadro {shown.frame+1}/{shown.frame_count} · {new Date(shown.available_at).toLocaleTimeString("pt-BR",{timeZone:"America/Sao_Paulo"})}</p><MobilityMap key={line} points={shown.points} fitPoints height={360} description="Posições históricas independentes disponíveis até o relógio do replay."/>{!ready&&<p role="status">{error?"Quadro solicitado indisponível; exibindo último quadro compatível.":"Carregando quadro solicitado; exibindo último quadro compatível."}</p>}<a href={shown.source_run}>Fonte dos quadros</a></>:<p role="status">{error?"Quadro indisponível.":"Aguardando quadro compatível com o relógio…"}</p>}</>}</section>;
}
