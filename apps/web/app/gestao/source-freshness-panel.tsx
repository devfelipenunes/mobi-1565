"use client";
import {useEffect,useState} from "react";
import {fetchForEffect} from "../lib/effect-fetch";
import {failureMessage} from "../lib/upstream-error";
import styles from "./workspace.module.css";
import {PilotMetricsPanel} from "./pilot-metrics-panel";
type Source={mode:string;state:string;collected_at:string|null;last_observed_at:string|null;age_seconds:number|null;records_received:number;records_rejected:number;providers:Record<string,string>};
const names:Record<string,string>={bus:"Ônibus",brt:"BRT",tram:"VLT"};
const states:Record<string,string>={observed:"Consulta concluída (cobertura não verificada)",pending:"Fornecedor pendente",incomplete:"Consulta incompleta",invalid:"Dados inválidos",rate_limited:"Limite de requisições atingido",unavailable:"Fonte indisponível",not_collected:"Ainda não coletado"};
export function SourceFreshnessPanel(){
  const [data,setData]=useState<Source[]|null>(null),[source,setSource]=useState<string|null>(null),[message,setMessage]=useState("Consultando estado do coletor…"),[reload,setReload]=useState(0);
  useEffect(()=>{const c=new AbortController();setData(null);setSource(null);setMessage("Consultando estado do coletor…");
    fetchForEffect("/api/operations/freshness",c.signal,6000).then(async r=>{
      if(!r.ok){const detail=await failureMessage(r);if(!c.signal.aborted)setMessage(detail+" O histórico possui diagnóstico separado.");return;}const x=await r.json();if(!Array.isArray(x.sources)||x.coverage_verified!==false)throw Error();
      if(!c.signal.aborted){setData(x.sources);setSource(x.source==="gtfs.bus"?"GTFS Realtime · ônibus":x.source==="its"?"ITS":null);setMessage("");}
    }).catch(()=>{if(!c.signal.aborted)setMessage("Coletor operacional não configurado ou indisponível. Os indicadores históricos continuam disponíveis.");});
    return ()=>c.abort();
  },[reload]);
  return <><section className={styles.card}><h2>Atualização das fontes · piloto</h2><p>Estado da coleta, não cobertura da frota. Páginas vazias ou pendentes não significam ausência de veículos.</p>
    <button onClick={()=>setReload(x=>x+1)}>Consultar novamente</button>{message&&<p role="status">{message}</p>}
    {source&&<p>Fonte selecionada: {source}. Fontes não combinadas.</p>}{data&&<div className={styles.operatorCards}>{data.map(s=><article key={s.mode}><h3>{names[s.mode]??s.mode}</h3><p>{states[s.state]??"Estado não reconhecido"}</p><dl><dt>Última coleta</dt><dd>{s.collected_at?new Date(s.collected_at).toLocaleString("pt-BR",{timeZone:"America/Sao_Paulo"}):"N/D"}</dd><dt>Idade na consulta (segundos)</dt><dd>{s.age_seconds??"N/D"}</dd><dt>Registros recebidos / rejeitados</dt><dd>{s.records_received} / {s.records_rejected}</dd></dl><p>Fornecedores: {Object.entries(s.providers??{}).map(([k,v])=>k+": "+v).join(", ")||"N/D"}</p></article>)}</div>}</section><PilotMetricsPanel/></>;
}
