"use client";
import {useEffect,useState} from "react";
import {FrameCache,FRAME_COUNT,frameTime,readFrame,matchesClock} from "../lib/historical-frame-cache";
import type {Positions} from "../lib/cco-display";
import styles from "./workspace.module.css";
const cache=new FrameCache();
type State={line:string;frame:number;data:Positions|null;error:boolean};
export function useHistoricalFrame(enabled:boolean,line:string,frame:number,clock?:string){
 const [state,setState]=useState<State|null>(null);
 const [retry,setRetry]=useState(0);
 const requested=state?.line===line&&state.frame===frame?state:null;
 const shown=enabled&&state?.line===line&&state.data&&matchesClock(state.data,clock)?state.data:null;
 const ready=!!(shown&&shown.frame===frame),error=!!requested?.error;
 useEffect(()=>{if(!enabled)return;const c=new AbortController();const delay=setTimeout(()=>{
   readFrame(cache,line,frame,c.signal).then(data=>{if(!c.signal.aborted)setState({line,frame,data,error:false});}).catch(()=>{if(!c.signal.aborted)setState(s=>({line,frame,data:s?.line===line?s.data:null,error:true}));});
 },100);return()=>{clearTimeout(delay);c.abort();};},[enabled,line,frame,retry]);
 useEffect(()=>{if(!enabled||!ready||frame>=FRAME_COUNT-1)return;const c=new AbortController();const delay=setTimeout(()=>{readFrame(cache,line,frame+1,c.signal).catch(()=>{});},100);return()=>{clearTimeout(delay);c.abort();};},[enabled,line,frame,ready]);
 return {positions:shown,ready,error,retry:()=>setRetry(x=>x+1)};
}
export function HistoricalFrameControls({frame,onFrame,ready,error,positions,onRetry,label="Quadro GPS da operação"}:{frame:number;onFrame:(n:number)=>void;ready:boolean;error:boolean;positions:Positions|null;onRetry:()=>void;label?:string}){
 const [playing,setPlaying]=useState(false),[speed,setSpeed]=useState(1);
 useEffect(()=>{if(!playing||!ready||error||frame>=FRAME_COUNT-1)return;const id=setTimeout(()=>onFrame(frame+1),1600/speed);return()=>clearTimeout(id);},[playing,ready,error,frame,speed,onFrame]);
 const active=playing&&!error&&frame<FRAME_COUNT-1;
 function seek(n:number){setPlaying(false);onFrame(n);}
 return <div className={styles.historicalControls} role="group" aria-label="Reprodução GPS histórica"><div className={styles.historicalClock}><strong>21/11 · {frameTime(frame)} BRT</strong><span>{frame+1}/{FRAME_COUNT} · histórico</span></div><div className={styles.historicalButtons}><button type="button" disabled={!frame} onClick={()=>seek(frame-1)} aria-label="Quadro anterior">‹</button><button type="button" onClick={()=>{if(error){onRetry();setPlaying(true);}else if(frame===FRAME_COUNT-1){onFrame(0);setPlaying(true);}else setPlaying(v=>!v);}}>{error?"Tentar novamente":active?"Pausar":"Reproduzir"}</button><button type="button" disabled={frame===FRAME_COUNT-1} onClick={()=>seek(frame+1)} aria-label="Próximo quadro">›</button><label>Velocidade <select value={speed} onChange={e=>setSpeed(Number(e.target.value))}><option value={1}>1×</option><option value={2}>2×</option><option value={4}>4×</option></select></label></div><input aria-label={label} aria-valuetext={frameTime(frame)+" BRT"} type="range" min={0} max={FRAME_COUNT-1} value={frame} onChange={e=>seek(Number(e.target.value))}/><small role="status">{error?"Quadro indisponível. ":ready?"Quadro carregado. ":"Carregando quadro solicitado. "}{positions?positions.total.toLocaleString("pt-BR")+" posições exibidas às "+frameTime(positions.frame):"Sem quadro exibido."}</small></div>;
}
