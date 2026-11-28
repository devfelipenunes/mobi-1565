"use client";
import {useState} from "react";
import {MobilityMap} from "./mobility-map";
import {snapshotPoints,snapshotTime} from "../lib/public-snapshot";
import type {VehicleMode} from "../lib/mobility-contract";
const modes:{id:VehicleMode;label:string;color:string;unit:string}[]=[{id:"bus",label:"Ônibus",color:"#81d8b9",unit:"registros de posição"},{id:"brt",label:"BRT",color:"#f4b860",unit:"registros de posição"},{id:"tram",label:"VLT",color:"#b0a5ff",unit:"registros de posição"},{id:"bicycle",label:"Bicicletas",color:"#69b7ff",unit:"estações"}];
export function SnapshotDashboard(){
 const [active,setActive]=useState<VehicleMode[]>(modes.map(m=>m.id));
 const points=snapshotPoints.filter(p=>p.mode&&active.includes(p.mode));
 return <div className="dashboard">
 <div className="snapshot-banner"><span className="badge">AMOSTRA REAL · NÃO AO VIVO</span><span>Coleta: {snapshotTime}</span></div>
 <section aria-label="Filtrar modais" className="modal-cards">{modes.map(m=><button key={m.id} className="modal-card" aria-pressed={active.includes(m.id)} onClick={()=>setActive(prev=>prev.includes(m.id)?prev.filter(x=>x!==m.id):[...prev,m.id])}><span className="modal-label"><i style={{background:m.color}}/>{m.label}</span><strong>{snapshotPoints.filter(p=>p.mode===m.id).length}</strong><span>{m.unit}</span></button>)}</section>
 <div className="map-panel"><div className="map-heading"><h2>Rede de mobilidade • Rio de Janeiro</h2><span data-testid="snapshot-count">{points.length} registros exibidos</span></div>
 <MobilityMap points={points} description="Amostra histórica de ITS e GBFS. As posições não representam a frota inteira nem disponibilidade atual." height={460} fitPoints />
 </div>
 <p className="source-note">Fontes: <a href="https://its.mobilidade.rio/docs">ITS Rio</a> (ônibus, BRT e VLT) · <a href="https://riodejaneiro.publicbikesystem.net/customer/gbfs/v3.0/gbfs.json">GBFS Bike Rio</a> (estações). Os registros de posição podem repetir um veículo. Os pontos permanecem disponíveis mesmo sem conexão com o backend.</p>
 </div>;
}
