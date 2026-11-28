"use client";
import {useEffect,useState} from "react";
import {failureMessage} from "../lib/upstream-error";
import {fetchForEffect} from "../lib/effect-fetch";
import {matchesDetail,type Overview,type Detail,type SourceEntry} from "../lib/backend-first";
import styles from "./workspace.module.css";
import {CandidateGeometry} from "./candidate-geometry";
const fmt=(n:number)=>n.toLocaleString("pt-BR",{maximumFractionDigits:2});
function useData<T>(query:string){
 const [state,setState]=useState<{query:string;value:T|null;error:boolean;message?:string}>({query:"",value:null,error:false});
 useEffect(()=>{const c=new AbortController();fetchForEffect("/api/cco/backend-first?"+query,c.signal,6000).then(async r=>{if(!r.ok){const message=await failureMessage(r);if(!c.signal.aborted)setState({query,value:null,error:true,message});return;}const value:T=await r.json();if(!c.signal.aborted)setState({query,value,error:false});}).catch(()=>{if(!c.signal.aborted)setState({query,value:null,error:true});});return()=>c.abort();},[query]);
 return state.query===query?state:{query,value:null,error:false};
}
export function InvestigationOverview(){
 const {value:d,error,message}=useData<Overview>("view=overview");
 return <section className={styles.card}><h2>Universo histórico da investigação</h2><p>Totais do catálogo completo, independentes dos filtros da fila. Os conjuntos de episódios se sobrepõem.</p>{d?<><div className={styles.metrics}><article><small>Observações candidatas</small><strong>{fmt(d.observations)}</strong></article><article><small>Grupos no ranking</small><strong>{fmt(d.rankings)}</strong></article><article><small>Episódios nominais</small><strong>{fmt(d.components.nominal_long)}</strong></article><article><small>Episódios duais</small><strong>{fmt(d.components.dual_long)}</strong></article></div><a href={d.source_run}>Fonte do catálogo</a></>:<p role="status">{error?(message??"Resumo indisponível."):"Carregando resumo…"}</p>}</section>;
}
export function EvidenceDetail({kind,expected,snapshot}:{kind:"candidate"|"episode";expected:{id:string;line:string;date:string;direction_id:string};snapshot:string}){
 const {value:d,error,message}=useData<Detail>("view="+kind+"&id="+expected.id);
 const valid=d&&matchesDetail(d,expected,snapshot);const [copied,setCopied]=useState(false);
 function download(){if(!valid||!d)return;const u=URL.createObjectURL(new Blob([JSON.stringify(d,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=u;a.download=kind+"-"+expected.id+".json";a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);}
 return <section className={styles.guidance}><h3>Detalhe individual verificado</h3>{valid&&d?<><p>{expected.line} · {expected.date} · sentido {expected.direction_id}</p>{kind==="episode"?<p>{fmt(Number(d.item.observations))} observações · até {fmt(Number(d.item.max_ratio))}× nominal</p>:<p>{fmt(Number(d.item.interval_s)/60)} min observados · {fmt(Number(d.item.nominal_s)/60)} min nominais</p>}{kind==="candidate"&&typeof d.item.stop_id==="string"&&<CandidateGeometry key={expected.id} id={expected.id} snapshot={snapshot} stop={d.item.stop_id}/>}<p>Snapshot compatível com o catálogo. <a href={d.source_run}>Fonte</a></p><div className={styles.filters}><button onClick={download}>Exportar detalhe JSON</button><button onClick={()=>{navigator.clipboard?.writeText(expected.id).then(()=>setCopied(true)).catch(()=>setCopied(false));}}>{copied?"ID copiado":"Copiar ID"}</button></div></>:<p role="status">{error||d?(message??"Detalhe indisponível ou versão incompatível."):"Conferindo evidência…"}</p>}</section>;
}
export function SourceCatalogPanel(){
 const {value:d,error,message}=useData<{sources:SourceEntry[]}>("view=sources"),v=useData<{api_version:string}>("view=version");
 return <section className="panel"><h2>Catálogo técnico de fontes</h2><p>API: {v.value?.api_version??"N/D"}. O catálogo descreve capacidades da fonte, não verifica disponibilidade atual.</p>{d?<div className="table-scroll"><table><thead><tr><th>Fonte</th><th>Modal</th><th>Formato</th><th>Capacidade</th><th>Tipo</th></tr></thead><tbody>{d.sources.map(s=><tr key={s.id}><td>{s.id}</td><td>{s.mode}</td><td>{s.format}</td><td>{s.capability}</td><td>{s.live?"Feed dinâmico (não verificado)":"Estático"}</td></tr>)}</tbody></table></div>:<p role="status">{error?(message??"Catálogo indisponível."):"Carregando fontes…"}</p>}</section>;
}
