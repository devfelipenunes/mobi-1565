"use client";
import {useEffect,useState} from "react";
import {FrameCache,frameCount,frameTime,readFrame,matchesClock,type Resolution} from "../lib/historical-frame-cache";
import type {Positions} from "../lib/cco-display";
import styles from "./workspace.module.css";
const cache=new FrameCache();
type State={line:string;resolution:Resolution;frame:number;data:Positions|null;error:boolean};
export function useHistoricalFrame(enabled:boolean,line:string,frame:number,clock?:string,resolution:Resolution=5){
 const [state,setState]=useState<State|null>(null);
 const [retry,setRetry]=useState(0);
 const requested=state?.line===line&&state.resolution===resolution&&state.frame===frame?state:null;
 const shown=enabled&&state?.line===line&&state.resolution===resolution&&state.data&&matchesClock(state.data,clock)?state.data:null;
 const ready=!!(shown&&shown.frame===frame),error=!!requested?.error;
 useEffect(()=>{if(!enabled)return;const c=new AbortController();const delay=setTimeout(()=>{
   readFrame(cache,line,frame,c.signal,fetch,resolution).then(data=>{if(!c.signal.aborted)setState({line,resolution,frame,data,error:false});}).catch(()=>{if(!c.signal.aborted)setState(s=>({line,resolution,frame,data:s?.line===line&&s.resolution===resolution?s.data:null,error:true}));});
 },100);return()=>{clearTimeout(delay);c.abort();};},[enabled,line,frame,retry,resolution]);
 useEffect(()=>{if(!enabled||!ready||frame>=frameCount(resolution)-1)return;const c=new AbortController();const delay=setTimeout(()=>{readFrame(cache,line,frame+1,c.signal,fetch,resolution).catch(()=>{});},100);return()=>{clearTimeout(delay);c.abort();};},[enabled,line,frame,ready,resolution]);
 return {positions:shown,ready,error,retry:()=>setRetry(x=>x+1)};
}
export function HistoricalFrameControls({frame,onFrame,ready,error,positions,onRetry,resolution=5,onResolution,label="Quadro GPS da operação"}:{frame:number;onFrame:(n:number)=>void;ready:boolean;error:boolean;positions:Positions|null;onRetry:()=>void;resolution?:Resolution;onResolution?:(n:Resolution)=>void;label?:string}){
 const [playing,setPlaying]=useState(false),[speed,setSpeed]=useState(1);
 const count=frameCount(resolution);
 useEffect(()=>{if(!playing||!ready||error||frame>=count-1)return;const id=setTimeout(()=>onFrame(frame+1),1600/speed);return()=>clearTimeout(id);},[playing,ready,error,frame,speed,onFrame,count]);
 const active=playing&&!error&&frame<count-1;
 function seek(n:number){setPlaying(false);onFrame(n);}
 return <div className={styles.historicalControls} role="group" aria-label="Reprodução GPS histórica"><div className={styles.historicalClock}><strong>21/11 · {frameTime(frame,resolution)} BRT</strong><span>{frame+1}/{count} · histórico</span></div><div className={styles.historicalButtons}><button type="button" disabled={!frame} onClick={()=>seek(frame-1)} aria-label="Quadro anterior">‹</button><button type="button" onClick={()=>{if(error){onRetry();setPlaying(true);}else if(frame===count-1){onFrame(0);setPlaying(true);}else setPlaying(v=>!v);}}>{error?"Tentar novamente":active?"Pausar":"Reproduzir"}</button><button type="button" disabled={frame===count-1} onClick={()=>seek(frame+1)} aria-label="Próximo quadro">›</button><label>Velocidade <select value={speed} onChange={e=>setSpeed(Number(e.target.value))}><option value={1}>1×</option><option value={2}>2×</option><option value={4}>4×</option></select></label></div>{onResolution&&<label>Resolução <select aria-label="Resolução GPS" value={resolution} onChange={e=>{setPlaying(false);onResolution(Number(e.target.value) as Resolution);}}><option value={5}>5 minutos · 18 quadros</option><option value={1}>1 minuto · 90 quadros</option></select></label>}{error&&resolution===1&&onResolution&&<button type="button" onClick={()=>{setPlaying(false);onResolution(5);}}>Usar 5 minutos</button>}<input aria-label={label} aria-valuetext={frameTime(frame,resolution)+" BRT"} type="range" min={0} max={count-1} value={frame} onChange={e=>seek(Number(e.target.value))}/><small role="status">{error?"Quadro indisponível. ":ready?"Quadro carregado. ":"Carregando quadro solicitado. "}{positions?positions.total.toLocaleString("pt-BR")+" posições exibidas às "+frameTime(positions.frame,resolution):"Sem quadro exibido."}</small></div>;
}
