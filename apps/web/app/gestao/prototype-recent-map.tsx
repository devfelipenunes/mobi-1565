"use client";
import {useEffect,useState} from "react";
import {MobilityMap} from "../components/mobility-map";
import {parseRecent,visibleRecent,type RecentFrame} from "../lib/prototype-recent";
import {fetchForEffect} from "../lib/effect-fetch";
import styles from "./workspace.module.css";
const time=(s:string)=>new Date(s).toLocaleString("pt-BR",{timeZone:"America/Sao_Paulo",day:"2-digit",month:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit"});
export function PrototypeRecentMap(){
 const [d,setD]=useState<RecentFrame|null>(null),[error,setError]=useState(false),[now,setNow]=useState(()=>Date.now());
 useEffect(()=>{const c=new AbortController();let timer:ReturnType<typeof setTimeout>;async function read(){
 if(c.signal.aborted)return;
 if(!document.hidden){try{const r=await fetchForEffect("/api/operations/recent-positions",c.signal,10000);if(!r.ok)throw Error("unavailable");const data=parseRecent(await r.json());if(!c.signal.aborted){setNow(Date.now());setD(data);setError(false);}}catch{if(!c.signal.aborted){setD(null);setError(true);}}}
 if(!c.signal.aborted)timer=setTimeout(read,60000);
 }void read();return()=>{c.abort();clearTimeout(timer);};},[]);
 useEffect(()=>{const id=setInterval(()=>setNow(Date.now()),5000);return()=>clearInterval(id);},[]);
 const points=visibleRecent(d,now);
 const expired=!!d?.received_at&&now-Date.parse(d.received_at)>180000;
 const clockInvalid=!!d&&Date.parse(d.checked_at)-now>30000;
 const state=error||clockInvalid?"unavailable":expired?"stale":d?.state??"loading";
 const messages:Record<string,string>={loading:"Consultando posições recentes…",unavailable:"Fonte recente indisponível.",rate_limited:"Fonte temporariamente limitada.",stale:"Dados desatualizados; posições ocultadas.",no_recent_observations:"Nenhuma observação suficientemente recente.",recent:points.length?"Posições recentes recebidas.":"Posições expiradas; aguardando nova consulta."};
 return <div className={styles.mapBody}><div className={styles.recentStatus}><p role="status">{messages[state]} {points.length?points.length.toLocaleString("pt-BR")+(points.length===1?" posição exibida.":" posições exibidas."):""}</p><p>{d?.received_at?"Consulta à fonte: "+time(d.received_at)+" BRT. ":""}GTFS-Realtime de ônibus · consulta sob demanda a cada minuto enquanto a tela estiver visível.</p><p>Sem filtro de linha, sentido ou data. Cobertura da frota não verificada; ausência de registros não significa ausência de ônibus. Os indicadores da operação continuam históricos.</p></div><MobilityMap points={points} height={600} description="Posições recentes, sem trajetórias individuais ou evidências históricas."/></div>;
}
