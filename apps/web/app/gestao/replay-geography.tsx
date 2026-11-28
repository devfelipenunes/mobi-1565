"use client";
import {useEffect,useState} from "react";
import {MobilityMap} from "../components/mobility-map";
import {fetchForEffect} from "../lib/effect-fetch";
import {parsePositions,type Positions} from "../lib/cco-display";
import {availableBy,replayGeoFrame} from "../lib/backend-first";
export function ReplayGeography({minute,clock,initialLine=""}:{minute:number;clock:string;initialLine?:string}){
 const [enabled,setEnabled]=useState(false),[line,setLine]=useState(initialLine),[input,setInput]=useState(initialLine),[d,setD]=useState<{line:string;data:Positions}|null>(null),[error,setError]=useState(false);
 const frame=replayGeoFrame(minute);
 useEffect(()=>{if(!enabled)return;const c=new AbortController();setError(false);fetchForEffect("/api/cco/display?"+new URLSearchParams({view:"positions",frame:String(frame),line}),c.signal,10000).then(async r=>{if(!r.ok)throw Error();const data=parsePositions(await r.json(),frame,line);if(!c.signal.aborted)setD({line,data});}).catch(()=>{if(!c.signal.aborted)setError(true);});return()=>c.abort();},[enabled,frame,line]);
 const shown=enabled&&d?.line===line&&d.data.frame===frame&&availableBy(d.data.available_at,clock)?d.data:null;
 return <section className="panel"><h2>Posições históricas sincronizadas</h2><p>Quadros independentes de cinco minutos, sem interpolação, sem trajetória individual ou frota ativa.</p><label><input type="checkbox" checked={enabled} onChange={e=>setEnabled(e.target.checked)}/> Mostrar mapa do replay</label>{enabled&&<><label>Filtrar código da linha <input maxLength={32} value={input} onChange={e=>setInput(e.target.value)}/></label><button onClick={()=>setLine(input.trim())}>Aplicar</button>{shown?<><p>{shown.total.toLocaleString("pt-BR")} posições observadas · quadro {frame+1}/18 · {new Date(shown.available_at).toLocaleTimeString("pt-BR",{timeZone:"America/Sao_Paulo"})}</p><MobilityMap key={line} points={shown.points} fitPoints height={360} description="Posições históricas independentes disponíveis até o relógio do replay."/><a href={shown.source_run}>Fonte dos quadros</a></>:<p role="status">{error?"Quadro indisponível.":"Aguardando quadro compatível com o relógio…"}</p>}</>}</section>;
}
