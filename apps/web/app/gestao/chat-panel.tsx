"use client";
import {useEffect,useRef,useState,type ReactNode} from "react";
import styles from "./chat-panel.module.css";

type Msg={role:"user"|"assistant";content:string;tools?:{label:string;title:string}[];notice?:string|null;mode?:"llm"|"local";calls?:{endpoint:string;status:number;source_run?:string;snapshot_sha256?:string}[]};
type Ctx={line?:string;day?:string;direction?:string;episode_id?:string};
const SUGGESTIONS=["Quais linhas têm mais intervalos longos?","Resuma as operadoras","Explique o ranking de planejamento","Mostre a linha 483"];
const NAMES:Record<string,string>={overview:"consultou a visão geral",data_quality:"consultou a qualidade dos dados",line_search:"buscou a linha no catálogo",line_profile:"consultou o perfil da linha",list_rankings:"consultou o ranking",list_candidates:"listou os candidatos",candidate_detail:"consultou o candidato",review_guidance:"consultou o checklist de revisão",list_episodes:"listou os episódios",episode_detail:"consultou o episódio",episode_observations:"consultou as observações do episódio",episode_guidance:"consultou as hipóteses do episódio",planning_profile:"consultou o planejamento",operator_summary:"consultou as operadoras",official_departures:"consultou as partidas oficiais",territorial_summary:"consultou o resumo territorial",historical_positions:"consultou as posições históricas",capabilities:"consultou o que o sistema sustenta",network_stats:"consultou as estatísticas da rede",data_sources:"consultou as fontes de dados",investigate_line:"investigou a linha",recurring_lines:"buscou linhas recorrentes",open_line:"abriu a linha na tela"};

function inline(text:string,onLine:(l:string)=>void):ReactNode[]{
 const out:ReactNode[]=[];const re=/\*\*(.+?)\*\*|\b([Ll]inhas?)\s+([A-Za-z]{0,4}\d{1,4}[A-Za-z]?)\b/g;let last=0,m:RegExpExecArray|null,i=0;
 while((m=re.exec(text))){
  if(m.index>last)out.push(text.slice(last,m.index));
  if(m[1])out.push(<strong key={i++}>{m[1]}</strong>);
  else {const line=m[3];out.push(<span key={i++}>{m[2]} <button type="button" className={styles.lk} onClick={()=>onLine(line)}>{line}</button></span>);}
  last=m.index+m[0].length;
 }
 if(last<text.length)out.push(text.slice(last));return out;
}
function Rich({text,onLine}:{text:string;onLine:(l:string)=>void}){
 const blocks:ReactNode[]=[];let items:string[]=[];let k=0;
 const flush=()=>{if(items.length){const it=items;items=[];blocks.push(<ul key={k++}>{it.map((x,j)=><li key={j}>{inline(x,onLine)}</li>)}</ul>);}};
 for(const raw of text.split("\n")){const ln=raw.replace(/^#+\s*/,"");const li=ln.match(/^\s*[-•*]\s+(.*)/);if(li){items.push(li[1]);continue;}flush();if(ln.trim())blocks.push(<p key={k++}>{inline(ln,onLine)}</p>);}
 flush();return <>{blocks}</>;
}

export function ChatPanel({context,onOpenLine}:{context:Ctx;onOpenLine:(line:string)=>void}){
 const [open,setOpen]=useState(false),[big,setBig]=useState(false),[msgs,setMsgs]=useState<Msg[]>([]),[input,setInput]=useState(""),[busy,setBusy]=useState(false);
 const ctrl=useRef<AbortController|null>(null),conv=useRef(0),bottom=useRef<HTMLDivElement>(null),field=useRef<HTMLInputElement>(null);
 useEffect(()=>{bottom.current?.scrollIntoView({block:"end"});},[msgs,busy,open]);
 useEffect(()=>{if(open)field.current?.focus();},[open]);
 useEffect(()=>()=>ctrl.current?.abort(),[]);
 const askRef=useRef<(q:string)=>void>(()=>{});
 useEffect(()=>{const h=(e:Event)=>{const q=(e as CustomEvent<string>).detail;if(typeof q==="string"&&q.trim()){setOpen(true);askRef.current(q);}};window.addEventListener("ri:ask",h);return()=>window.removeEventListener("ri:ask",h);},[]);
 // The BFF rejects messages over 2000 characters; a long earlier answer must not block the next question.
 async function ask(text:string){
  const q=text.trim();if(!q||busy)return;
  const history=[...msgs,{role:"user" as const,content:q}];setMsgs(history);setInput("");setBusy(true);
  const c=new AbortController();ctrl.current=c;const id=conv.current;
  const payload={messages:history.slice(-12).map(m=>({role:m.role,content:m.content.slice(0,2000)})),context:{line:context.line||undefined,day:context.day||undefined,direction:context.direction||undefined,episode_id:context.episode_id||undefined}};
  try{
   const r=await fetch("/api/cco/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload),signal:AbortSignal.any([c.signal,AbortSignal.timeout(58000)])});
   if(!r.ok)throw Error("chat");
   const d=await r.json();
   if(conv.current!==id)return;
   const seen=new Set<string>(),tools:{label:string;title:string}[]=[];
   for(const t of (d.tools_used??[]) as {name:string;endpoints?:string[]}[]){const label=NAMES[t.name]??t.name;if(seen.has(label))continue;seen.add(label);tools.push({label,title:(t.endpoints??[]).join("\n")||"sem chamada à API"});}
   setMsgs(h=>[...h,{role:"assistant",content:d.answer,tools,notice:d.notice,mode:d.mode,calls:d.api_calls}]);
   const a=(d.actions??[]).find((x:{type:string})=>x.type==="open_line");if(a)onOpenLine(a.line);
  }catch(e){
   if(conv.current!==id)return;
   if(c.signal.aborted&&!(e instanceof DOMException&&e.name==="TimeoutError"))setMsgs(h=>[...h,{role:"assistant",content:"Interrompido."}]);
   else setMsgs(h=>[...h,{role:"assistant",content:"Não consegui responder agora. Tente de novo em instantes.",notice:"Assistente indisponível."}]);
  }finally{ctrl.current=null;setBusy(false);}
 }
 askRef.current=ask;
 const sugg=context.line?["O que está acontecendo na linha "+context.line+"?",...SUGGESTIONS.slice(0,3)]:SUGGESTIONS;
 return <div className={styles.root}>
  <button type="button" className={styles.fab} aria-label="Abrir o assistente de IA" aria-expanded={open} onClick={()=>setOpen(o=>!o)} data-testid="chat-fab">
   <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3h11A2.5 2.5 0 0 1 20 5.5v8a2.5 2.5 0 0 1-2.5 2.5H10l-4.2 3.6c-.5.4-1.3 0-1.3-.6V16A2.5 2.5 0 0 1 4 13.5z" fill="#fff"/><path d="M12 6.2l.9 2.5 2.5.9-2.5.9-.9 2.5-.9-2.5-2.5-.9 2.5-.9z" fill="#00AECF"/></svg>
   <span className={styles.fabLabel}>Perguntar ao assistente</span></button>
  <section className={`${styles.panel} ${open?styles.on:""} ${big?styles.big:""}`} role="dialog" aria-label="Assistente Rio Integra" aria-hidden={!open} inert={!open} data-testid="chat-panel">
   <header className={styles.head}><span className={styles.spark}><svg width="14" height="14" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2l2.6 7.4L22 12l-7.4 2.6L12 22l-2.6-7.4L2 12l7.4-2.6z" fill="#fff"/></svg></span>
    <div><b>Assistente Rio Integra</b><small>pergunte sobre linhas, episódios e operadoras</small></div>
    <button type="button" className={styles.x} aria-label="Nova conversa" title="Nova conversa" onClick={()=>{conv.current++;ctrl.current?.abort();setMsgs([]);}}>↺</button>
    <button type="button" className={styles.x} aria-label="Ampliar" title="Ampliar" onClick={()=>setBig(b=>!b)}>⤢</button>
    <button type="button" className={styles.x} aria-label="Fechar" title="Fechar" onClick={()=>setOpen(false)}>×</button></header>
   <div className={styles.body} aria-live="polite">
    {msgs.length===0&&<div className={`${styles.msg} ${styles.bot}`}><p>Oi! Sou o assistente do Rio Integra. Consulto o histórico de 7, 14 e 21/11 e os registros oficiais de agosto. <strong>Não há dados ao vivo</strong>, e o que eu mostro são indícios a verificar. Pergunte o que quiser sobre linhas, episódios ou operadoras.</p></div>}
    {msgs.map((m,i)=><div key={i} style={{display:"contents"}}>
     {m.tools?.slice(0,6).map(t=><div key={t.label} className={styles.tool} title={t.title}>{t.label}</div>)}
     <div className={`${styles.msg} ${m.role==="user"?styles.me:styles.bot}`}>{m.role==="user"?<p>{m.content}</p>:<Rich text={m.content} onLine={onOpenLine}/>}</div>
     {m.mode&&<div className={styles.tool}>{m.mode==="llm"?"IA · histórico":"Regras locais · histórico"}</div>}
     {!!m.calls?.length&&<details className={styles.tool}><summary>Consultas e evidências ({m.calls.length})</summary>{m.calls.map((c,j)=><div key={j}>{c.endpoint} · HTTP {c.status}{c.snapshot_sha256&&<div>Snapshot: {c.snapshot_sha256}</div>}{c.source_run&&<div>Fonte: {c.source_run}</div>}</div>)}</details>}
     {m.notice&&<div className={styles.tool}>{m.notice}</div>}
    </div>)}
    {busy&&<div className={`${styles.msg} ${styles.bot} ${styles.typing}`} data-testid="chat-typing"><i/><i/><i/></div>}
    <div ref={bottom}/>
   </div>
   {!busy&&<div className={styles.chips}>{(msgs.length===0?sugg:sugg.slice(0,3)).map(s=><button key={s} type="button" onClick={()=>ask(s)}>{s}</button>)}</div>}
   <form className={styles.form} onSubmit={e=>{e.preventDefault();if(busy){ctrl.current?.abort();return;}ask(input);}}>
    <input ref={field} value={input} onChange={e=>setInput(e.target.value)} maxLength={2000} autoComplete="off" placeholder="Pergunte, ex.: como está a linha 483?" aria-label="Pergunta"/>
    <button type="submit" disabled={!busy&&!input.trim()}>{busy?"Parar":"Enviar"}</button></form>
   <p className={styles.note}>Respostas geradas por IA a partir de dados históricos. Prévia, não é apuração oficial.</p>
  </section>
 </div>;
}
