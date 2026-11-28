"use client";
import {useEffect,useState} from "react";
import {CAPABILITIES,parseReadiness,type BackendReadiness,type Capability} from "../lib/backend-readiness";
import {fetchForEffect} from "../lib/effect-fetch";
import {requestId} from "../lib/upstream-error";
import styles from "./workspace.module.css";
const labels:Record<Capability,string>={investigation:"Catálogo de investigações",geometry:"Geometria das paradas",replay:"Replay histórico",network_display:"Rede de transporte",positions:"Posições históricas",operational_detail:"Detalhamento operacional",drilldown:"Investigação detalhada"};
export function BackendReadinessPanel(){
 const [data,setData]=useState<BackendReadiness|null>(null),[message,setMessage]=useState("Verificando capacidades históricas…"),[reload,setReload]=useState(0);
 useEffect(()=>{
  const controller=new AbortController();setData(null);setMessage("Verificando capacidades históricas…");
  fetchForEffect("/api/backend-ready",controller.signal,8000).then(async r=>{
   const id=requestId(r.headers);
   try{
    const d=parseReadiness(await r.json(),r.status);
    if(!controller.signal.aborted){setData(d);setMessage(d.status==="ready"?"Capacidades históricas validadas.":"Capacidades históricas parcialmente indisponíveis."+(id?" Referência: "+id:""));}
   }catch{if(!controller.signal.aborted)setMessage("Diagnóstico indisponível. Nenhuma capacidade presumida."+(id?" Referência: "+id:""));}
  }).catch(()=>{if(!controller.signal.aborted)setMessage("Diagnóstico indisponível. Nenhuma capacidade presumida.");});
  return()=>controller.abort();
 },[reload]);
 return <section className={styles.card}><h2>Disponibilidade do backend · histórico</h2><p role="status">{message}</p><button onClick={()=>setReload(n=>n+1)}>Verificar capacidades</button>
 {data&&<><div className={styles.operatorCards}>{CAPABILITIES.map(key=><article key={key}><h3>{labels[key]}</h3><p>{data.checks[key]==="ready"?"Validada":"Indisponível"}</p></article>)}<article><h3>Posições históricas · 1 minuto</h3><p>{data.checks.minute_positions==="ready"?"Validada":data.checks.minute_positions==="unavailable"?"Indisponível":"Não verificada nesta versão"}</p></article></div><p>Amostra ao vivo: {data.live_sample_enabled?"habilitada, não verificada":"desabilitada"}. Piloto: {data.pilot_configured?"configurado, não verificado":"não configurado"}. Disponibilidade externa e cobertura da frota não verificadas.</p></>}
 </section>;
}
