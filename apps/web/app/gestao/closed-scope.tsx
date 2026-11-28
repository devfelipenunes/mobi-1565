"use client";
import {useState} from "react";
import styles from "./workspace.module.css";
export type Scope={day:string;line:string;direction:string};
export function ScopeForm({scope,onApply}:{scope:Scope;onApply:(s:Scope)=>void}){
 const [draft,setDraft]=useState(scope);
 return <form className={styles.scopeForm} onSubmit={e=>{e.preventDefault();onApply({...draft,line:draft.line.trim()});}}><strong>Recorte compartilhado</strong><label>Data <select value={draft.day} onChange={e=>setDraft(s=>({...s,day:e.target.value}))}><option value="">Todos os dias</option>{["07","14","21"].map(d=><option key={d} value={"2026-11-"+d}>{d}/11/2026</option>)}</select></label><label>Linha <input maxLength={32} value={draft.line} onChange={e=>setDraft(s=>({...s,line:e.target.value}))}/></label><label>Sentido GTFS <select value={draft.direction} onChange={e=>setDraft(s=>({...s,direction:e.target.value}))}><option value="">Todos</option><option value="0">0</option><option value="1">1</option></select></label><button type="submit">Aplicar recorte</button><button type="button" onClick={()=>{const empty={day:"",line:"",direction:""};setDraft(empty);onApply(empty);}}>Limpar recorte</button></form>;
}
export function ContextDisclosure({children}:{children:React.ReactNode}){const [open,setOpen]=useState(false);return <details className={styles.contextDisclosure} onToggle={e=>setOpen(e.currentTarget.open)}><summary>Contexto complementar e universo histórico</summary>{open&&children}</details>;}

export function ExperimentalDisclosure({children}:{children:React.ReactNode}){const [open,setOpen]=useState(false);return <details className={styles.contextDisclosure} onToggle={e=>setOpen(e.currentTarget.open)}><summary>Referências contratuais e financeiras experimentais</summary>{open&&children}</details>;}
