"use client";
import {useState} from "react";
import type {EvidencePage,Row} from "../lib/closure-evidence";
import {DECISIONS,reviewEvidenceMatches,makeEpisodeReview,type Decision} from "../lib/episode-review.ts";
export function LocalReview({episode,data}:{episode:Row;data:EvidencePage}){
 const [decision,setDecision]=useState<Decision>("indeterminado"),[note,setNote]=useState(""),[saved,setSaved]=useState<Record<string,unknown>|null>(null);
 const valid=reviewEvidenceMatches(episode,data);
 function save(){try{setSaved(makeEpisodeReview(episode,data,decision,note,new Date().toISOString()));}catch{setSaved(null);}}
 function exportDecision(){if(!saved)return;const url=URL.createObjectURL(new Blob([JSON.stringify(saved,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="rio-integra-revisao-"+episode.id+".json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
 return <article className="incident"><h3>Revisão humana do agrupamento</h3><p>{String(episode.observations)} observações vinculadas. Revisão retrospectiva, sem autuação ou aviso público.</p><p className="muted">Registro local nesta tela, exportável; não há autenticação de operador nem armazenamento no servidor. A decisão vincula a página de evidências exibida, não todos os membros.</p>{!valid&&<p role="alert">Evidências incompatíveis; revisão indisponível.</p>}<label>Decisão da revisão <select value={decision} onChange={e=>{setDecision(e.target.value as Decision);setSaved(null)}}>{DECISIONS.map(x=><option key={x}>{x}</option>)}</select></label><label>Justificativa <textarea maxLength={1000} value={note} onChange={e=>{setNote(e.target.value);setSaved(null)}}/></label><button disabled={!note.trim()||!valid} onClick={save}>Registrar revisão local</button>{saved&&<><p role="status">Revisão registrada nesta tela. Exporte antes de sair.</p><button onClick={exportDecision}>Exportar decisão JSON</button></>}</article>;
}
