"use client";
import {useEffect,useState} from "react";
import {SnapshotDashboard} from "./snapshot-dashboard";
import {LiveSample} from "./live-sample";
import {SourceEvidencePanel} from "./source-evidence-panel";
import {InvestigationPanel} from "./investigation-panel";
import {ReviewPanel,TerritoryPanel} from "./review-panel";
import {ContextPanel} from "./context-panel";
import {evidenceFallback,parseEvidence,totals,type Evidence,type EvidenceDay} from "../lib/operation-evidence";
const tabs=["Visão geral","Linhas e sentidos","Histórico","Qualidade dos dados","Relatórios"] as const;
type Tab=typeof tabs[number];
const number=(x:number)=>x.toLocaleString("pt-BR");
const date=(s:string)=>s.split("-").reverse().join("/");
function Kpi({label,value,context}:{label:string;value:string;context:string}){return <article className="kpi"><p>{label}</p><strong>{value}</strong><small>{context}</small></article>}
function HistoricalTable({days}:{days:EvidenceDay[]}){return <div className="table-scroll"><table><thead><tr><th>Data</th><th>Chegadas</th><th>Intervalos</th><th>Mediana</th><th>&gt;20 min</th><th>&lt;2 min</th></tr></thead><tbody>{days.map(d=><tr key={d.date}><td>{date(d.date)}</td><td>{number(d.rows)}</td><td>{number(d.intervals)}</td><td>{number(d.median_min)} min</td><td>{number(d.over_20_min)}</td><td>{number(d.under_2_min)}</td></tr>)}</tbody></table></div>}
export function LinePanel(){
 const [data,setData]=useState<{items:{id:string;short_name:string;long_name:string;route_type:string}[];has_more:boolean;offset:number;total?:number;captured_at?:string;source?:string}|null>(null);
 const [status,setStatus]=useState("idle");
 async function load(offset:number){setStatus("loading");try{const r=await fetch("/api/operations/lines?offset="+offset,{signal:AbortSignal.timeout(6000)});if(!r.ok){setData(null);setStatus(r.status===503?"missing":"error");return;}setData(await r.json());setStatus("ok");}catch{setData(null);setStatus("error");}}
 return <section className="panel"><h2>Linhas e sentidos</h2><p className="muted">Cadastro estático GTFS. Não representa oferta atual; sentidos e viagens ainda não foram associados.</p><button className="primary" disabled={status==="loading"} onClick={()=>load(0)}>Consultar linhas GTFS</button>
 <p role="status" className="muted">{status==="loading"?"Consultando…":status==="missing"?"Snapshot GTFS não configurado no servidor.":status==="error"?"Consulta indisponível.":status==="ok"?"Cadastro estático carregado.":"Nenhum cadastro consultado."}</p>
 {data&&<><p className="muted">{data.total!==undefined&&number(data.total)+" linhas no cadastro estático. "}{data.captured_at&&"Coleta: "+new Date(data.captured_at).toLocaleString("pt-BR",{timeZone:"America/Sao_Paulo"})+" (Brasília). "}Fonte: SMTR, Prefeitura do Rio de Janeiro.</p><div className="table-scroll"><table><thead><tr><th>ID</th><th>Linha</th><th>Descrição</th><th>Tipo GTFS</th></tr></thead><tbody>{data.items.map(x=><tr key={x.id}><td>{x.id}</td><td>{x.short_name}</td><td>{x.long_name}</td><td>{x.route_type}</td></tr>)}</tbody></table></div><button disabled={data.offset===0||status==="loading"} onClick={()=>load(data.offset-25)}>Anterior</button> <button disabled={!data.has_more||status==="loading"} onClick={()=>load(data.offset+25)}>Próxima</button></>}
 </section>;
}
export function OperationsDashboard(){
 const [tab,setTab]=useState<Tab>("Visão geral"),[evidence,setEvidence]=useState<Evidence>(evidenceFallback),[origin,setOrigin]=useState("Amostra versionada"),[day,setDay]=useState("all");
 useEffect(()=>{const controller=new AbortController();fetch("/api/operations/evidence",{signal:AbortSignal.any([controller.signal,AbortSignal.timeout(5000)])}).then(async r=>{if(!r.ok)return;const v=parseEvidence(await r.json());setEvidence(v);setOrigin("API interna");}).catch(()=>{});return ()=>controller.abort();},[]);
 const days=evidence.days.filter(d=>day==="all"||d.date===day),sum=totals(days);
 function download(){const csv=["data;chegadas;intervalos;mediana_min;acima_20_min;abaixo_2_min",...days.map(d=>[d.date,d.rows,d.intervals,d.median_min,d.over_20_min,d.under_2_min].join(";"))].join("\n");const url=URL.createObjectURL(new Blob(["\ufeff"+csv],{type:"text/csv;charset=utf-8"}));const a=document.createElement("a");a.href=url;a.download="mobi-1565-evidencia-historica.csv";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
 const filter=<label className="period">Período histórico <select value={day} onChange={e=>setDay(e.target.value)}><option value="all">7, 14 e 21/11/2026</option>{evidence.days.map(d=><option key={d.date} value={d.date}>{date(d.date)}</option>)}</select></label>;
 const source=<p className="muted evidence-note">Fonte: <a href={evidence.source}>chegadas observadas · execução validada</a> · {origin}. Limiares exploratórios, não representam infrações, comboios confirmados ou oferta planejada.</p>;
 return <div className="app-shell">
 <aside className="sidebar"><div className="brand">RIO INTEGRA</div><small>INTELIGÊNCIA URBANA</small><p className="nav-label">INVESTIGAÇÃO HISTÓRICA</p><nav aria-label="Investigação histórica">{tabs.map(t=><button key={t} aria-current={tab===t?"page":undefined} onClick={()=>setTab(t)}>{t}</button>)}</nav><p className="sidebar-location">Rio de Janeiro • RJ</p></aside>
 <main className="workspace"><header className="workspace-header"><h1>{tab==="Visão geral"?"Visão geral histórica":tab}</h1><span className="mode-badge">MODO HISTÓRICO</span></header>
 <p className="subtitle">Investigue evidências de regularidade do transporte coletivo do Rio de Janeiro. Janelas de 7, 14 e 21/11/2026, 10h–11h30 (Brasília).</p>
 {tab==="Visão geral"&&<><div className="period-row">{filter}<span className="muted">Indicadores históricos — não ao vivo</span></div><ContextPanel day={day}/><div className="kpi-grid">
 <Kpi label="Chegadas observadas" value={number(sum.rows)} context="Registros públicos históricos"/><Kpi label="Intervalos observados" value={number(sum.intervals)} context="Entre veículos distintos"/><Kpi label="Intervalos acima de 20 min" value={number(sum.over_20_min)} context="Limiar exploratório"/><Kpi label="Intervalos abaixo de 2 min" value={number(sum.under_2_min)} context="Sinal para investigação"/>
 </div><div className="monitor-grid"><section className="panel map-workspace"><h2>Mapa operacional</h2><p className="muted">Posições históricas, não ocorrências confirmadas.</p><SnapshotDashboard/></section><section className="panel priorities"><h2>Prioridades para investigar</h2><p className="muted">Limiares absolutos descritivos; use o ranking contextualizado para priorizar.</p>
 <article className="incident"><small>ATENÇÃO · HISTÓRICO</small><strong>Intervalos elevados</strong><p>{number(sum.over_20_min)} observações acima de 20 min.</p></article>
 <article className="incident"><small>ATENÇÃO · HISTÓRICO</small><strong>Intervalos muito curtos</strong><p>{number(sum.under_2_min)} observações abaixo de 2 min; comboio não confirmado.</p></article>
 <article className="incident"><small>SEM EVIDÊNCIA ATUAL</small><strong>Oferta planejada × observada</strong><p>A comparação de intervalos existe; a cobertura de oferta integral ainda é insuficiente.</p></article>
 <button className="text-button" onClick={()=>setTab("Linhas e sentidos")}>Investigar ranking contextualizado →</button></section></div>
 <section className="panel"><h2>Evidência operacional</h2><HistoricalTable days={days}/>{source}</section>
 <section className="panel unavailable"><h2>Monitoramento atual</h2><p className="muted">Linhas monitoradas, intervalos anormais, comboios e baixa oferta atuais: indisponíveis até validação da cobertura e da programação.</p></section>
 <details className="live-panel"><summary>Amostra de mobilidade real (consulta à fonte)</summary><p>Consulta opcional e limitada; não substitui monitoramento contínuo.</p><LiveSample/></details></>}
 {tab==="Histórico"&&<><section className="panel"><h2>Regularidade observada</h2>{filter}<div className="kpi-grid"><Kpi label="Chegadas" value={number(sum.rows)} context="Registros históricos"/><Kpi label="Intervalos" value={number(sum.intervals)} context="Observados"/><Kpi label="Acima de 20 min" value={number(sum.over_20_min)} context="Descritivo"/><Kpi label="Abaixo de 2 min" value={number(sum.under_2_min)} context="Descritivo"/></div><HistoricalTable days={days}/>{source}</section><InvestigationPanel/><TerritoryPanel/></>}
 {tab==="Linhas e sentidos"&&<><ReviewPanel/><LinePanel/></>}
 {tab==="Qualidade dos dados"&&<><section className="panel"><h2>Cobertura e limitações</h2><p className="muted">Grupos por linha, geometria, parada e sequência; elegibilidade mínima de quatro observações.</p><div className="table-scroll"><table><thead><tr><th>Data</th><th>Grupos observados</th><th>Grupos elegíveis</th><th>Elegibilidade</th></tr></thead><tbody>{evidence.days.map(d=><tr key={d.date}><td>{date(d.date)}</td><td>{number(d.groups)}</td><td>{number(d.eligible_groups)}</td><td>{(100*d.eligible_groups/d.groups).toLocaleString("pt-BR",{maximumFractionDigits:1})}%</td></tr>)}</tbody></table></div><p className="muted">Não mede cobertura da frota, pontualidade contratual ou qualidade atual de GPS.</p>{source}<p><a href="/api/health">Saúde do frontend</a> · <a href="/api/backend-health">Conexão com backend</a></p></section><SourceEvidencePanel/><ReviewPanel initial="official"/></>}
 {tab==="Relatórios"&&<section className="panel"><h2>Exportar evidências</h2><p className="muted">CSV de agregados históricos, sem identificadores de veículos e sem alegações de fiscalização.</p>{filter}<HistoricalTable days={days}/><button className="primary" onClick={download}>Baixar CSV</button>{source}</section>}
 <footer>Rio Integra · Inteligência operacional · Evidências públicas e verificáveis</footer></main></div>
}
