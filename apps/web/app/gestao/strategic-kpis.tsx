"use client";
import {useEffect,useState} from "react";
import styles from "./workspace.module.css";

type Row={intervals:number;nominal:number;long:number;long_components:number;short:number;short_components:number};
const fmt=(n:number)=>n.toLocaleString("pt-BR");
const pct=(n:number)=>n.toLocaleString("pt-BR",{maximumFractionDigits:1})+"%";

/** Visão da rede em quatro perguntas: está no ritmo? onde o passageiro espera demais? onde os ônibus andam colados? quanto já foi decidido? */
export function StrategicKpis({day,cases,decided}:{day:string;cases:number|null;decided:number}){
 const [rows,setRows]=useState<Row[]|null>(null);
 useEffect(()=>{const c=new AbortController();fetch("/api/cco/analytics?"+new URLSearchParams({view:"overview",day}),{signal:c.signal}).then(r=>r.ok?r.json():null).then(d=>{if(!c.signal.aborted&&Array.isArray(d?.rows))setRows(d.rows as Row[]);}).catch(()=>{});return()=>c.abort();},[day]);
 const sum=(k:keyof Row)=>rows?rows.reduce((a,r)=>a+(Number(r[k])||0),0):0;
 const nominal=sum("nominal"),long=sum("long"),short=sum("short");
 const onTime=nominal?100*(nominal-long-short)/nominal:null;
 const done=cases?Math.min(100,100*decided/cases):0;
 const tone=onTime===null?"":onTime>=90?"ok":onTime>=80?"warn":"bad";
 return <div className={styles.metrics+" "+styles.kpis} data-tour="indicators" aria-label="Indicadores da rede">
  <article data-tone={tone}><small>Regularidade da rede</small><strong>{onTime===null?"N/D":pct(onTime)}</strong><span>dos intervalos medidos no ritmo programado</span><i className={styles.kpiBar}><b style={{width:(onTime??0)+"%"}}/></i></article>
  <article data-tone="bad"><small>Esperas longas</small><strong>{rows?fmt(long):"N/D"}</strong><span>vezes em que o ônibus demorou mais que o dobro do programado{rows&&nominal?" ("+pct(100*long/nominal)+")":""}</span></article>
  <article data-tone="warn"><small>Ônibus colados</small><strong>{rows?fmt(sum("short_components")):"N/D"}</strong><span>trechos com ônibus muito próximos, que deixam buracos depois</span></article>
  <article data-tone={done>0?"ok":""}><small>Casos decididos</small><strong>{fmt(decided)}<em> de {cases===null?"N/D":fmt(cases)}</em></strong><span>casos agrupados com decisão registrada</span><i className={styles.kpiBar}><b style={{width:done+"%"}}/></i></article>
 </div>;
}
