"use client";
import {useEffect,useState} from "react";
import {MobilityMap} from "../components/mobility-map";
import {parseRecent,visibleRecent,type RecentFrame} from "../lib/gtfs-recent";
import {fetchForEffect} from "../lib/effect-fetch";
import styles from "./workspace.module.css";
const time=(s:string)=>new Date(s).toLocaleString("pt-BR",{timeZone:"America/Sao_Paulo",day:"2-digit",month:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit"});
export function RecentPositionsMap({line,direction}:{line:string;direction:string}){
 const [result,setResult]=useState<{scope:string;data:RecentFrame|null;failed:boolean}|null>(null),[now,setNow]=useState(()=>Date.now());
 const scope=JSON.stringify([line,direction]);
 useEffect(()=>{const c=new AbortController();let timer:ReturnType<typeof setTimeout>;async function read(){
 if(c.signal.aborted)return;
 if(!document.hidden){try{const r=await fetchForEffect("/api/operations/recent-positions?"+new URLSearchParams({line,direction}),c.signal,7000);if(!r.ok)throw Error("pilot unavailable");const data=parseRecent(await r.json(),line,direction);if(!c.signal.aborted){setNow(Date.now());setResult({scope,data,failed:false});}}catch{if(!c.signal.aborted)setResult({scope,data:null,failed:true});}}
 if(!c.signal.aborted)timer=setTimeout(read,60000);
 }void read();return()=>{c.abort();clearTimeout(timer);};},[line,direction,scope]);
 useEffect(()=>{const timer=setInterval(()=>setNow(Date.now()),5000);return()=>clearInterval(timer);},[]);
 const current=result?.scope===scope?result:null,d=current?.data??null;
 const points=visibleRecent(d,now);
 const expired=!!d?.received_at&&now-Date.parse(d.received_at)>180000;
 const clockInvalid=!!d&&Date.parse(d.checked_at)-now>30000;
 const state=current?.failed?"unavailable":clockInvalid?"unavailable":expired?"stale":d?.state??"loading";
 const messages:Record<string,string>={loading:"Consultando o piloto…",unavailable:"Piloto indisponível ou não configurado.",stale:"Última coleta desatualizada; posições ocultadas.",no_recent_observations:"Não há observações suficientemente recentes.",no_match:"Nenhuma posição com associação validada no filtro.",recent:points.length?"Posições recentes do piloto GTFS-Realtime.":"Posições expiradas; aguardando nova coleta."};
 return <div className={styles.mapBody}><p role="status">{messages[state]} {points.length?points.length.toLocaleString("pt-BR")+" posições exibidas.":""}</p><p>{d?.received_at?"Última coleta: "+time(d.received_at)+" BRT. ":""}Atualização de leitura a cada 60 segundos, apenas com esta tela aberta. Cobertura da frota não verificada; ausência de registros não significa ausência de ônibus.</p>{d&&state==="recent"&&d.matched_total!==null&&<p>Associação exata ao GTFS: {d.matched_total.toLocaleString("pt-BR")} de {d.recent_total?.toLocaleString("pt-BR")} posições recentes na coleta consultada. Filtros de linha/sentido excluem registros sem associação.</p>}<MobilityMap points={points} height={600} fitPoints description="Posições recentes do piloto, sem trajetórias individuais ou camada histórica."/><p>Fonte: GTFS-Realtime ônibus da Prefeitura do Rio. Piloto não representa monitoramento integral nem incidentes confirmados. Não se aplica a data histórica selecionada.</p></div>;
}
