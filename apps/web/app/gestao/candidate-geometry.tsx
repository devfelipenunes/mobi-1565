"use client";
import {useEffect,useState} from "react";
import {fetchForEffect} from "../lib/effect-fetch";
import {parseGeometry} from "../lib/cco-geometry";
import {MobilityMap} from "../components/mobility-map";
export function CandidateGeometry({id,snapshot,stop}:{id:string;snapshot:string;stop:string}){
 const [show,setShow]=useState(false),[d,setD]=useState<ReturnType<typeof parseGeometry>|null>(null),[error,setError]=useState(false);
 useEffect(()=>{if(!show)return;const c=new AbortController();setD(null);setError(false);fetchForEffect("/api/cco/geometry?"+new URLSearchParams({ids:id,snapshot}),c.signal,6000).then(async r=>{if(!r.ok)throw Error();const x=parseGeometry(await r.json(),[id],snapshot);if(x.points[0]?.stop_id!==stop)throw Error("stop mismatch");if(!c.signal.aborted)setD(x);}).catch(()=>{if(!c.signal.aborted)setError(true);});return()=>c.abort();},[show,id,snapshot,stop]);
 return <section><button onClick={()=>setShow(v=>!v)}>{show?"Ocultar localização":"Ver parada da evidência"}</button>{show&&(d&&d.catalog_sha256===snapshot&&d.points[0]?.id===id&&d.points[0]?.stop_id===stop?<><MobilityMap points={d.points} fitPoints height={240} description="Parada GTFS vinculada à evidência histórica, não incidente confirmado."/><p>Parada {stop} · geometria GTFS verificada</p></>:<p role="status">{error?"Geometria indisponível ou incompatível.":"Carregando localização…"}</p>)}</section>;
}
