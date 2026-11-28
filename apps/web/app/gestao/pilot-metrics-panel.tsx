"use client";
import {useEffect,useState} from "react";
import {fetchForEffect} from "../lib/effect-fetch";
import {failureMessage} from "../lib/upstream-error";
import styles from "./workspace.module.css";
type Metrics={source?:string;start:string;cutoff:string;received_observations:number;estimated_passages:number;observed_intervals:number;candidate_count:number;gtfs_sha256:string;materialization_sha256:string};
export function PilotMetricsPanel(){
 const [data,setData]=useState<Metrics|null>(null),[message,setMessage]=useState("Consultando processamento piloto…"),[refresh,setRefresh]=useState(0);
 useEffect(()=>{const c=new AbortController();setData(null);setMessage("Consultando processamento piloto…");
   fetchForEffect("/api/operations/pilot-metrics",c.signal,6000).then(async r=>{
     if(!r.ok){const detail=await failureMessage(r);if(!c.signal.aborted)setMessage(detail+" O histórico possui diagnóstico separado.");return;}const d=await r.json();
     if(d.kind!=="operational_pilot_metrics"||d.coverage_verified!==false||d.field_validated!==false)throw Error();
     if(!c.signal.aborted){setData(d);setMessage("");}
   }).catch(()=>{if(!c.signal.aborted)setMessage("Processamento piloto indisponível ou não configurado. O histórico auditado permanece disponível.");});
   return ()=>c.abort();
 },[refresh]);
 const date=(s:string)=>new Date(s).toLocaleString("pt-BR",{timeZone:"America/Sao_Paulo"});
 return <section className={styles.card}><h2>Processamento operacional · piloto de ônibus</h2><p>Janela de recebimento, não frota completa. Passagens estimadas por GPS; sem validação independente nem alertas confirmados.</p><button onClick={()=>setRefresh(x=>x+1)}>Atualizar resultado</button>{message&&<p role="status">{message}</p>}
 {data&&<><p>Fonte: {data.source==="gtfs.bus"?"GTFS Realtime — ônibus":data.source==="its"?"ITS":"não informada"}. Janela: {date(data.start)} a {date(data.cutoff)}. {Date.now()-Date.parse(data.cutoff)>300000?"Resultado desatualizado (>5 min).":""}</p><dl><dt>Observações recebidas</dt><dd>{data.received_observations}</dd><dt>Passagens estimadas</dt><dd>{data.estimated_passages}</dd><dt>Intervalos observados</dt><dd>{data.observed_intervals}</dd><dt>Candidatos exploratórios</dt><dd>{data.candidate_count}</dd></dl><p>GTFS: <code>{data.gtfs_sha256.slice(0,12)}</code> · Resultado: <code>{data.materialization_sha256.slice(0,12)}</code>. Zero registros não comprova ausência de ônibus.</p></>}
 </section>;
}
