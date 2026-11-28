"use client";
import {useEffect,useState} from "react";
import {fetchForEffect} from "../lib/effect-fetch";
import {capabilityTone,redeTotals,type Rede,type RedeDay,type CapabilityId,type Tone} from "../lib/cco-rede";
import styles from "./rede-panel.module.css";

const nf=(n:number,d=0)=>n.toLocaleString("pt-BR",{maximumFractionDigits:d,minimumFractionDigits:d});
const pct=(n:number,d:number,digits=1)=>d?nf(100*n/d,digits)+"%":"N/D";
const dayLabel=(d:string)=>d.slice(8)+"/"+d.slice(5,7);

const CAPABILITY_NAMES:Record<CapabilityId,string>={regularity:"Regularidade",planned_observed:"Planejado × observado",recurrence:"Recorrência",trajectory:"Trajetória e velocidade",irregularity:"Irregularidade",financial:"Financeiro",safety:"Segurança",demand:"Demanda"};
const STATE_LABELS:Record<string,string>={historical_supported:"Sustentado no histórico",reference_agreement_supported:"Concorda com a referência",partial_nominal_reference:"Parcial",candidate_only:"Somente candidatos",blocked_for_financial_claims:"Bloqueado",blocked_for_safety_claims:"Bloqueado",blocked_for_demand_claims:"Bloqueado"};
const GATES:Record<string,string>={
 "causal live alert and coverage validation":"Validar alerta causal ao vivo e a cobertura",
 "official schedule and observed-trip reconciliation":"Conciliar a programação oficial com as viagens observadas",
 "new days and stable ranking":"Novos dias e ranking estável",
 "independent field reference and per-service lower tail":"Referência independente de campo e cauda inferior por serviço",
 "independent labeled episodes and alert latency":"Episódios rotulados de forma independente e latência de alerta",
 "official payable mileage, regime and apuration":"Quilometragem paga, regime e apuração oficiais",
 "confirmed units and independent incident evidence":"Unidades confirmadas e evidência independente de incidentes",
 "independent aggregate boardings and temporal matching":"Embarques agregados independentes e alinhamento temporal",
};
const TONE_LABEL:Record<Tone,string>={ok:"Disponível",partial:"Parcial",blocked:"Bloqueado"};

const LIMITATIONS=[
 "Apenas três janelas históricas de 90 minutos (sábados 07, 14 e 21/11/2026, das 10h às 11h30).",
 "A referência derivada de GPS não é verdade de campo independente.",
 "Não há incidentes ao vivo, conciliação de viagens válidas, quilometragem faturável, rótulos de segurança nem demanda de passageiros.",
 "A diferença estimada de espera (EWT) é condicional a intervalos completos e elegíveis; não é ponderada por passageiros.",
 "Candidatos não são eventos confirmados nem têm acurácia de classificação medida.",
 "Exposição nominal por parada não equivale a viagens planejadas; GPS ausente é indeterminado.",
];

function Skeleton(){
 return <div className={styles.skeleton} role="status" aria-label="Carregando indicadores da rede"><div className={styles.kpis}>{[0,1,2,3].map(i=><i key={i} className={styles.skBlock}/>)}</div><div className={styles.cards}>{[0,1,2].map(i=><i key={i} className={styles.skCard}/>)}</div></div>;
}

function Kpi({label,value,hint,accent}:{label:string;value:string;hint:string;accent?:boolean}){
 return <article className={styles.kpi}><small>{label}</small><strong data-accent={accent||undefined}>{value}</strong><span>{hint}</span></article>;
}

function BarCard({title,note,days,value,display,max}:{title:string;note:string;days:RedeDay[];value:(d:RedeDay)=>number;display:(d:RedeDay)=>string;max?:number}){
 const top=max??Math.max(...days.map(value),0.0001);
 return <article className={styles.card}><h3>{title}</h3><p className={styles.note}>{note}</p>
  <ul className={styles.bars}>{days.map(d=><li key={d.date}><span className={styles.barLabel}>{dayLabel(d.date)}</span><span className={styles.track} aria-hidden="true"><i style={{width:Math.max(2,Math.min(100,100*value(d)/top))+"%"}}/></span><b>{display(d)}</b></li>)}</ul></article>;
}

function SupplyRange({days}:{days:RedeDay[]}){
 const top=3;const pos=(v:number)=>Math.min(100,100*v/top)+"%";
 return <article className={styles.card}><h3>Oferta observada ÷ nominal</h3><p className={styles.note}>Distribuição por grupo parada–traçado–janela com pelo menos 4 registros. 1,0 significa passagens observadas iguais à exposição nominal.</p>
  <ul className={styles.ranges}>{days.map(d=><li key={d.date}><span className={styles.barLabel}>{dayLabel(d.date)}</span>
   <span className={styles.rangeTrack} role="img" aria-label={`Dia ${dayLabel(d.date)}: mediana ${nf(d.supplyP50,2)}, P90 ${nf(d.supplyP90,2)}, P95 ${nf(d.supplyP95,2)}`}>
    <i className={styles.ref} style={{left:pos(1)}}/>
    <i className={styles.span} style={{left:pos(d.supplyP50),width:`calc(${pos(d.supplyP95)} - ${pos(d.supplyP50)})`}}/>
    <i className={styles.dot} style={{left:pos(d.supplyP50)}}/>
   </span><b>{nf(d.supplyP50,2)} <small>/ P95 {nf(d.supplyP95,2)}</small></b></li>)}</ul>
  <p className={styles.legend}><i className={styles.ref}/> 1,0 = nominal · ponto = mediana · faixa = mediana até P95 · {nf(days.reduce((a,d)=>a+d.supplyGroups,0))} grupos comparáveis</p></article>;
}

function GpsQuality({days}:{days:RedeDay[]}){
 const t=redeTotals(days);
 const withSpeed=days.filter(d=>d.speedMaeKmh!==null&&d.speedMaeMps!==null);
 const kmh=withSpeed.length?withSpeed.reduce((a,d)=>a+(d.speedMaeKmh??0),0)/withSpeed.length:null;
 const mps=withSpeed.length?withSpeed.reduce((a,d)=>a+(d.speedMaeMps??0),0)/withSpeed.length:null;
 return <article className={styles.card}><h3>Qualidade dos pares de GPS</h3><p className={styles.note}>Pares consecutivos de registros do mesmo veículo aceitos pelo filtro de movimento.</p>
  <ul className={styles.bars}>{days.map(d=><li key={d.date}><span className={styles.barLabel}>{dayLabel(d.date)}</span><span className={styles.track} aria-hidden="true"><i style={{width:100*d.validPairs/d.acceptedPairs+"%"}}/></span><b>{pct(d.validPairs,d.acceptedPairs)}</b></li>)}</ul>
  <p className={styles.legend}>Barras: pares com progresso válido ao longo do traçado.</p>
  <dl className={styles.facts}>
   <div><dt>Timestamps conflitantes</dt><dd>{pct(t.conflicting,t.acceptedPairs)} dos pares aceitos</dd></div>
   {kmh!==null&&mps!==null&&<div><dt>Unidade da velocidade informada</dt><dd>Erro médio de {nf(kmh,1)} se for km/h contra {nf(mps,0)} se for m/s: km/h concilia melhor com o deslocamento observado.</dd></div>}
  </dl></article>;
}

function Capabilities({data}:{data:Rede}){
 return <section aria-labelledby="rede-cap"><div className={styles.sectionHead}><h2 id="rede-cap">O que o produto sustenta hoje</h2><p>Maturidade de cada capacidade, com o que falta para liberar afirmações mais fortes.</p></div>
  <ul className={styles.caps}>{data.capabilities.map(c=>{const tone=capabilityTone(c.state);return <li key={c.id} data-tone={tone}><div><strong>{CAPABILITY_NAMES[c.id]}</strong><span className={styles.chip} data-tone={tone}>{TONE_LABEL[tone]}</span></div><em>{STATE_LABELS[c.state]??c.state}</em><p><b>Próximo passo:</b> {GATES[c.nextGate]??c.nextGate}</p></li>;})}</ul></section>;
}

export function RedePanel(){
 const [data,setData]=useState<Rede|null>(null),[error,setError]=useState(false),[retry,setRetry]=useState(0);
 useEffect(()=>{
  const c=new AbortController();setError(false);setData(null);
  fetchForEffect("/api/cco/rede",c.signal,6000).then(async r=>{if(!r.ok)throw Error();const x=await r.json();if(x.kind!=="network_in_numbers"||!Array.isArray(x.days)||x.days.length!==3||!Array.isArray(x.capabilities))throw Error();if(!c.signal.aborted)setData(x as Rede);}).catch(()=>{if(!c.signal.aborted)setError(true);});
  return()=>c.abort();
 },[retry]);
 const t=data?redeTotals(data.days):null;
 return <section className={styles.root} data-testid="rede-panel">
  <div className={styles.head}><div><span className={styles.eyebrow}>Rede de ônibus · 3 janelas históricas</span><h1>Rede em números</h1><p>O que os dados de GPS permitem medir sobre a rede, quão confiáveis são essas medidas e onde estão os limites do que pode ser afirmado.</p></div><span className={styles.badge}>Histórico · não ao vivo</span></div>
  {error&&<div className={styles.error} role="alert"><p>Indicadores indisponíveis; nenhum valor foi presumido.</p><button onClick={()=>setRetry(x=>x+1)}>Tentar novamente</button></div>}
  {!data&&!error&&<Skeleton/>}
  {data&&t&&<>
   <div className={styles.kpis}>
    <Kpi label="Intervalos analisados" value={nf(t.intervals)} hint="entre veículos distintos, 3 janelas" accent/>
    <Kpi label="Deslocamento observado" value={nf(t.shapeKm)+" km"} hint="soma ao longo do traçado; não é quilometragem paga"/>
    <Kpi label="Chegadas recuperadas" value={pct(t.matched,t.referenceArrivals)} hint={nf(t.matched)+" de "+nf(t.referenceArrivals)+" da referência"}/>
    <Kpi label="Robustez a perda de 20% dos registros" value={pct(t.retained,t.matched)} hint="das chegadas casadas permanecem casadas"/>
   </div>
   <div className={styles.sectionHead}><h2>Comparação entre os três sábados</h2><p>Cada barra usa a própria escala do indicador; valores de dias diferentes não devem ser somados quando são percentis.</p></div>
   <div className={styles.cards}>
    <BarCard title="Deslocamento ao longo do traçado" note="Soma dos trechos entre registros consecutivos com progresso válido." days={data.days} value={d=>d.shapeKm} display={d=>nf(d.shapeKm)+" km"}/>
    <BarCard title="Chegadas de referência recuperadas" note="Parcela das chegadas de referência reproduzida pela estimativa causal." days={data.days} value={d=>d.matched/d.referenceArrivals} display={d=>pct(d.matched,d.referenceArrivals)} max={1}/>
    <BarCard title="Robustez do replay" note="Chegadas ainda casadas após descartar 20% dos registros." days={data.days} value={d=>d.retainedAfterDrop20/d.matched} display={d=>pct(d.retainedAfterDrop20,d.matched)} max={1}/>
    <BarCard title="Diferença estimada de espera (P95)" note="Minutos de excesso de espera estimado no percentil 95, por estratos elegíveis." days={data.days} value={d=>d.ewtP95} display={d=>nf(d.ewtP95,2)+" min"}/>
    <SupplyRange days={data.days}/>
    <GpsQuality days={data.days}/>
   </div>
   <Capabilities data={data}/>
   <details className={styles.limits}><summary>Limitações e fonte</summary><ul>{LIMITATIONS.map(l=><li key={l}>{l}</li>)}</ul><p><a href={data.source}>Execução de origem dos dados</a> · sem inferência de passageiros, operação atual ou confirmação de incidentes.</p></details>
  </>}
 </section>;
}
