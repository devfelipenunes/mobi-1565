"use client";
import {useEffect,useState} from "react";
import {failureMessage} from "../lib/upstream-error";
import {fetchForEffect} from "../lib/effect-fetch";
import {currentRequest,type RequestState} from "../lib/request-scope";
export function useScopedData<T>(path:string,timeout=8000){
 const [state,setState]=useState<RequestState<T>>({key:"",data:null,error:false});
 useEffect(()=>{if(!path)return;const c=new AbortController();setState({key:path,data:null,error:false});fetchForEffect(path,c.signal,timeout).then(async r=>{if(!r.ok){const message=await failureMessage(r);if(!c.signal.aborted)setState({key:path,data:null,error:true,message});return;}const data:T=await r.json();if(!c.signal.aborted)setState({key:path,data,error:false});}).catch(()=>{if(!c.signal.aborted)setState({key:path,data:null,error:true});});return()=>c.abort();},[path,timeout]);
 const d=currentRequest(state,path);
 return {data:d.data,status:!path?"Selecione um recorte.":d.error?(d.message??"Dados indisponíveis. Nenhum resultado presumido."):d.data?"":"Carregando dados…"};
}
