"use client";
import {useEffect,useState} from "react";
import Link from "next/link";
import {loadReviews,STORAGE_KEY,reviewKey,type Review} from "../lib/cco-review";
export function CcoNoticeSimulator({channel}:{channel:"passageiro"|"whatsapp"}){
 const [reviews,setReviews]=useState<Review[]>([]),[status,setStatus]=useState("Carregando simulação…");
 useEffect(()=>{function read(){try{setReviews(loadReviews(localStorage.getItem(STORAGE_KEY)));setStatus("Sessão local carregada.");}catch{setReviews([]);setStatus("Sessão local indisponível.");}}read();window.addEventListener("storage",read);return()=>window.removeEventListener("storage",read);},[]);
 const notices=reviews.filter(r=>r.decision!=="rejected"&&r.notice&&!r.closedAt);
 return <main style={{maxWidth:720,margin:"auto",padding:24}}><Link href="/gestao">Voltar à gestão</Link><h1>{channel==="passageiro"?"Rio Integra · passageiro":"Rio Integra · simulador de WhatsApp"}</h1><p role="note">Simulação no mesmo navegador, não é canal oficial. Não há mensagens externas, inscrições, previsão ou garantia de operação. As informações referem-se a revisão de dados históricos.</p><p role="status">{status}</p>{notices.length===0?<p>Nenhum aviso simulado ativo.</p>:<section aria-label="Avisos simulados">{notices.map(r=><article key={reviewKey(r.snapshot,r.candidateId)} style={{border:"1px solid #a8b6c4",borderRadius:12,padding:16,marginBottom:12}}><strong>{channel==="whatsapp"?"Mensagem simulada":"Aviso simulado"}</strong><p>{r.notice}</p><small>Referência: {r.candidateId}</small></article>)}</section>}</main>;
}
