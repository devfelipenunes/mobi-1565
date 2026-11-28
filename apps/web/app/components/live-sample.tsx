"use client";
import {useState} from "react";
import {MobilityMap, type MapPoint} from "./mobility-map";
import {parseSample,isMode,type VehicleMode} from "../lib/mobility-contract";

export function LiveSample(){
  const [mode,setMode]=useState<VehicleMode>("bus");
  const [state,setState]=useState("idle");
  const [points,setPoints]=useState<MapPoint[]>([]);
  const [timestamp,setTimestamp]=useState("");
  async function load(){
    setState("loading");setPoints([]);setTimestamp("");
    try{
      const r=await fetch("/api/vehicles?mode="+encodeURIComponent(mode),{cache:"no-store",signal:AbortSignal.timeout(15000)});
      if(!r.ok){setState(r.status===503?"not_configured":r.status===429?"busy":"error");return;}
      const body=parseSample(await r.json());
      setPoints(body.points.map(p=>({...p,mode})));setTimestamp(body.received_at??"");setState(body.points.length?"data":"empty");
    }catch{setState("error");}
  }
  const messages:Record<string,string>={idle:"Nenhuma fonte consultada.",loading:"Consultando amostra...",not_configured:"Conexão ao backend ou amostra real não habilitada.",busy:"Outra consulta está em andamento. Tente novamente em alguns segundos.",error:"Dados indisponíveis. Nenhuma posição exibida.",empty:"Fonte respondeu sem posições.",data:"Amostra limitada, não representa toda a rede."};
  return <div>
    <label>Modal <select value={mode} disabled={state==="loading"} onChange={e=>{if(!isMode(e.target.value))return;setMode(e.target.value);setPoints([]);setState("idle");setTimestamp("");}}><option value="bus">Ônibus</option><option value="brt">BRT</option><option value="tram">VLT</option><option value="bicycle">Bicicletas</option></select></label>{" "}
    <button disabled={state==="loading"} onClick={load}>Consultar amostra real</button>
    <p role="status">{messages[state]} {state==="data"&&points.length+" posições."} {timestamp&&"Recebido em "+timestamp}</p>
    {points.length>0&&<p className="muted">Horário de observação: {points.some(p=>p.observed_at)?points.filter(p=>p.observed_at).map(p=>new Date(p.observed_at!).toLocaleTimeString("pt-BR",{timeZone:"America/Sao_Paulo"})).join(", ")+" (Brasília)":"não informado pela fonte"}. Recebimento não comprova atualidade da posição; amostra pode estar em cache por até 30 segundos.</p>}
    {points.length>0&&<MobilityMap points={points} fitPoints description="Consulta técnica por modal; pontos de bicicletas representam estações, não veículos." />}
  </div>;
}
