"use client";
import {useCallback,useEffect,useLayoutEffect,useRef,useState} from "react";
import {createPortal} from "react-dom";

type Step={tab:string;sel:string;k:string;t:string;d:string};
const KEY="ri_onboarding_v1";
const STEPS:Step[]=[
 {tab:"Operação",sel:"[data-tour=map]",k:"Operação",t:"A rede no mapa",d:"Cada ponto é uma parada com intervalos fora do padrão. Quanto mais quente a cor, mais observações; os vermelhos pulsam. Os pontos verdes são ônibus com GPS no replay. Passe o mouse e clique para abrir o detalhe."},
 {tab:"Operação",sel:"[data-tour=map-tools]",k:"Operação",t:"Filtros do mapa",d:"Ligue e desligue camadas, filtre por concentração (Todas, Alta+, Muito alta) e pause ou arraste o replay do GPS."},
 {tab:"Operação",sel:"[data-tour=queue]",k:"Operação",t:"A fila do que pede decisão",d:"Os casos chegam agrupados por linha e sentido. Busque uma linha, troque o dia ou veja as observações uma a uma. Comece pelo topo."},
 {tab:"Operação",sel:"[data-tour=indicators]",k:"Operação",t:"Indicadores",d:"Quantos intervalos pedem investigação, quantos episódios estão no filtro e quantas decisões você já registrou."},
 {tab:"Operação",sel:"[data-tour=queue]",k:"Operação",t:"Investigar e decidir",d:"Ao abrir um caso, o detalhe aparece aqui ao lado com a evidência e o que conferir. Você aprova, ajusta ou rejeita, e a decisão fica registrada."},
 {tab:"Operadoras",sel:"[data-tour=nav-Operadoras]",k:"Operadoras",t:"Contratos e consórcios",d:"Apuração por consórcio e referências do contrato para a reunião com a operadora."},
 {tab:"Avisos",sel:"[data-tour=nav-Investigações]",k:"Investigações",t:"Investigações e avisos",d:"Episódios, ranking, indicadores e avisos. Decisões aprovadas com texto geram uma prévia simulada; nenhuma mensagem é publicada."},
 {tab:"Operação",sel:"[data-tour=help]",k:"Ajuda",t:"Rever o tour",d:"Use o botão ? no topo sempre que quiser rever este passo a passo."},
];

export function Onboarding({onTab}:{onTab:(t:string)=>void}){
 const [welcome,setWelcome]=useState(false),[i,setI]=useState(-1),[box,setBox]=useState<{l:number;t:number;w:number;h:number}|null>(null),[tip,setTip]=useState({x:0,y:0});
 const tipRef=useRef<HTMLDivElement>(null),goRef=useRef<HTMLButtonElement>(null);
 useEffect(()=>{if(navigator.webdriver)return;let seen="1";try{seen=localStorage.getItem(KEY)??"";}catch{}if(!seen){const id=setTimeout(()=>setWelcome(true),900);return()=>clearTimeout(id);}},[]);
 useEffect(()=>{if(welcome)setTimeout(()=>goRef.current?.focus(),50);},[welcome]);
 const end=useCallback((done:boolean)=>{setI(-1);setWelcome(false);setBox(null);try{localStorage.setItem(KEY,done?"feito":"pulado");}catch{}if(done)onTab("Operação");},[onTab]);
 const place=useCallback(()=>{
  if(i<0)return;const el=document.querySelector(STEPS[i].sel);if(!el)return;
  const r=el.getBoundingClientRect(),pad=6,head=(document.querySelector("header")?.getBoundingClientRect().bottom??0);
  const top=Math.max(head+4,r.top-pad),bottom=Math.min(innerHeight-4,r.bottom+pad);
  setBox({l:r.left-pad,t:top,w:r.width+pad*2,h:Math.max(0,bottom-top)});
  const t=tipRef.current,tw=t?.offsetWidth??340,th=t?.offsetHeight??200,gap=14;let x:number,y:number;
  if(r.right+gap+tw<innerWidth-8){x=r.right+gap;y=r.top;}else if(r.left-gap-tw>8){x=r.left-gap-tw;y=r.top;}else if(bottom+gap+th<innerHeight-8){x=r.left+r.width/2-tw/2;y=bottom+gap;}else{x=r.left+r.width/2-tw/2;y=top-gap-th;}
  setTip({x:Math.max(8,Math.min(innerWidth-tw-8,x)),y:Math.max(8,Math.min(innerHeight-th-8,y))});
 },[i]);
 useEffect(()=>{
  if(i<0)return;onTab(STEPS[i].tab);
  const id=setTimeout(()=>{const el=document.querySelector(STEPS[i].sel);if(!el){if(i+1<STEPS.length)setI(i+1);else end(true);return;}
   const head=(document.querySelector("header")?.getBoundingClientRect().bottom??0),r=el.getBoundingClientRect(),room=innerHeight-head-24;
   if(r.top<head+12||r.bottom>innerHeight-12)window.scrollBy({top:r.height>room?r.top-head-16:r.top-head-(room-r.height)/2,behavior:"instant" as ScrollBehavior});
   place();},220);
  return()=>clearTimeout(id);
 },[i,onTab,end,place]);
 useLayoutEffect(()=>{place();},[place,box?.w]);
 useEffect(()=>{if(i<0&&!welcome)return;const k=(e:KeyboardEvent)=>{if(e.key==="Escape")end(false);else if(i>=0&&e.key==="ArrowRight")setI(x=>x+1<STEPS.length?x+1:x);else if(i>0&&e.key==="ArrowLeft")setI(x=>x-1);};
  addEventListener("keydown",k);addEventListener("resize",place);addEventListener("scroll",place,true);
  return()=>{removeEventListener("keydown",k);removeEventListener("resize",place);removeEventListener("scroll",place,true);};},[i,welcome,end,place]);
 const st=i>=0?STEPS[i]:null;
 return <>
  <button className="ri-tourb" data-tour="help" aria-label="Ver o tour de boas-vindas" title="Ver o tour de boas-vindas" onClick={()=>{setI(-1);setWelcome(true);}}>?</button>
  {typeof document!=="undefined"&&createPortal(<>{welcome&&<div className="ri-onb-w" role="dialog" aria-modal="true" aria-labelledby="ri-onb-h" onClick={e=>{if(e.target===e.currentTarget)end(false);}}>
   <div className="ri-onb-c">
    <div className="hd"><small>Primeiro acesso</small><h2 id="ri-onb-h">Bem-vindo ao Rio Integra</h2><p>Protótipo com dados históricos, não ao vivo. Ele lê o GPS da rede, mostra onde a regularidade merece atenção e organiza a evidência para você decidir.</p></div>
    <div className="bd"><ol className="ri-onb-steps">
     <li><i>1</i><div><b>Detectar</b><span>As regras comparam os intervalos do GPS com a programação e acendem as paradas fora do padrão.</span></div></li>
     <li><i>2</i><div><b>Investigar</b><span>Cada caso chega com a evidência e o que conferir. O assistente ajuda a ler o caso antes de concluir.</span></div></li>
     <li><i>3</i><div><b>Decidir</b><span>Você aprova, ajusta ou rejeita. A decisão fica registrada localmente; avisos são apenas prévias simuladas.</span></div></li>
    </ol></div>
    <div className="ft"><small>{STEPS.length} passos, menos de um minuto.</small><div><button className="ri-onb-b g" onClick={()=>end(false)}>Agora não</button> <button ref={goRef} className="ri-onb-b p" onClick={()=>{setWelcome(false);setI(0);}}>Fazer o tour</button></div></div>
   </div></div>}
  {st&&box&&<div className="ri-onb-s" style={{left:box.l,top:box.t,width:box.w,height:box.h}}/>}
  {st&&<div ref={tipRef} className="ri-onb-t" role="dialog" aria-label={st.t} style={{left:tip.x,top:tip.y,visibility:box?"visible":"hidden"}}>
   <button className="ri-onb-x" aria-label="Fechar o tour" onClick={()=>end(false)}>×</button>
   <div className="k">{st.k} · {i+1} de {STEPS.length}</div><h3>{st.t}</h3><p>{st.d}</p>
   <div className="nav"><div className="dots">{STEPS.map((_,j)=><i key={j} className={j===i?"on":""}/>)}</div>
    {i?<button className="ri-onb-b g" onClick={()=>setI(i-1)}>Voltar</button>:<button className="ri-onb-b g" onClick={()=>end(false)}>Pular</button>}
    <button className="ri-onb-b p" autoFocus onClick={()=>i+1<STEPS.length?setI(i+1):end(true)}>{i===STEPS.length-1?"Começar a usar":"Próximo"}</button></div>
  </div>}</>,document.body)}
 </>;
}
