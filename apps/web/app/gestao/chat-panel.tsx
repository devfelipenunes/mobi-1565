"use client";
import {useEffect,useRef,useState,type ReactNode} from "react";
import styles from "./chat-panel.module.css";

type Msg={role:"user"|"assistant";content:string;meta?:string};
type Ctx={line?:string;day?:string;direction?:string};
const SUGGESTIONS=["Quais linhas têm mais intervalos longos?","Resuma as operadoras","Explique o ranking de planejamento","Mostre a linha 483"];
const NAMES:Record<string,string>={line_profile:"perfil da linha",list_rankings:"ranking",list_episodes:"episódios",episode_guidance:"hipóteses do episódio",review_guidance:"checklist",planning_profile:"planejamento",operator_summary:"operadoras",open_line:"abrir linha"};

function inline(text:string,onLine:(l:string)=>void):ReactNode[]{
 const out:ReactNode[]=[];const re=/\*\*(.+?)\*\*|\b([Ll]inhas?)\s+([A-Za-z]{0,4}\d{1,4}[A-Za-z]?)\b/g;let last=0,m:RegExpExecArray|null,i=0;
 while((m=re.exec(text))){
  if(m.index>last)out.push(text.slice(last,m.index));
  if(m[1])out.push(<strong key={i++}>{m[1]}</strong>);
  else out.push(<span key={i++}>{m[2]} <button type="button" className={styles.lk} onClick={()=>onLine(m![3])}>{m[3]}</button></span>);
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
 const ctrl=useRef<AbortController|null>(null),bottom=useRef<HTMLDivElement>(null);
 useEffect(()=>{bottom.current?.scrollIntoView({block:"end"});},[msgs,busy,open]);
 useEffect(()=>()=>ctrl.current?.abort(),[]);
 async function ask(text:string){
  const q=text.trim();if(!q||busy)return;
  const history=[...msgs,{role:"user" as const,content:q}];setMsgs(history);setInput("");setBusy(true);
  const c=new AbortController();ctrl.current=c;
  const payload={messages:history.slice(-12).map(m=>({role:m.role,content:m.content})),context:{line:context.line||undefined,day:context.day||undefined,direction:context.direction||undefined}};
  try{
   const r=await fetch("/api/cco/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload),signal:AbortSignal.any([c.signal,AbortSignal.timeout(58000)])});
   if(!r.ok)throw Error("chat");
   const d=await r.json();
   const meta=[d.mode==="llm"?"IA":"sem IA",...(d.tools_used??[]).slice(0,4).map((t:{name:string})=>NAMES[t.name]??t.name)].join(" · ")+(d.notice?" — "+d.notice:"");
   setMsgs(h=>[...h,{role:"assistant",content:d.answer,meta}]);
   const a=(d.actions??[]).find((x:{type:string})=>x.type==="open_line");if(a)onOpenLine(a.line);
  }catch(e){
   if(c.signal.aborted&&!(e instanceof DOMException&&e.name==="TimeoutError"))setMsgs(h=>[...h,{role:"assistant",content:"Interrompido."}]);
   else setMsgs(h=>[...h,{role:"assistant",content:"Não consegui responder agora. Tente de novo em instantes.",meta:"indisponível"}]);
  }finally{ctrl.current=null;setBusy(false);}
 }
 return <>
  <button type="button" className={styles.fab} aria-label="Abrir o assistente de IA" aria-expanded={open} onClick={()=>setOpen(o=>!o)} data-testid="chat-fab">{open?"×":"IA"}</button>
  {open&&<section className={`${styles.panel} ${big?styles.big:""}`} role="dialog" aria-label="Assistente Rio Integra" data-testid="chat-panel">
   <header className={styles.head}><div><strong>Assistente Rio Integra</strong><small>pergunte sobre linhas, episódios e operadoras</small></div>
    <button type="button" aria-label="Nova conversa" title="Nova conversa" onClick={()=>{ctrl.current?.abort();setMsgs([]);}}>↺</button>
    <button type="button" aria-label="Ampliar" title="Ampliar" onClick={()=>setBig(b=>!b)}>⤢</button>
    <button type="button" aria-label="Fechar" title="Fechar" onClick={()=>setOpen(false)}>×</button></header>
   <div className={styles.body} aria-live="polite">
    {msgs.length===0&&<div className={`${styles.msg} ${styles.bot}`}><p>Oi! Posso consultar o histórico de 7, 14 e 21/11 e os registros oficiais de agosto. Não há dados ao vivo, e o que eu mostro são indícios a verificar.</p></div>}
    {msgs.map((m,i)=><div key={i} className={`${styles.msg} ${m.role==="user"?styles.me:styles.bot}`}>{m.role==="user"?<p>{m.content}</p>:<Rich text={m.content} onLine={onOpenLine}/>}{m.meta&&<small className={styles.meta}>{m.meta}</small>}</div>)}
    {busy&&<div className={`${styles.msg} ${styles.bot}`} data-testid="chat-typing"><span className={styles.dots}><i/><i/><i/></span></div>}
    <div ref={bottom}/>
   </div>
   {msgs.length===0&&<div className={styles.chips}>{SUGGESTIONS.map(s=><button key={s} type="button" onClick={()=>ask(s)}>{s}</button>)}</div>}
   <form className={styles.form} onSubmit={e=>{e.preventDefault();if(busy){ctrl.current?.abort();return;}ask(input);}}>
    <input value={input} onChange={e=>setInput(e.target.value)} maxLength={2000} placeholder="Pergunte, ex.: como está a linha 483?" aria-label="Pergunta"/>
    <button type="submit" disabled={!busy&&!input.trim()}>{busy?"Parar":"Enviar"}</button></form>
   <p className={styles.note}>Respostas geradas por IA a partir de dados históricos. Prévia, não é apuração oficial.</p>
  </section>}
 </>;
}
