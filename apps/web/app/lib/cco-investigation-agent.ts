import {detailQuery,parseDetail} from "./cco-detail.ts";
import {drillQuery,parseDrill} from "./cco-drilldown.ts";
// Bounded tool selection: the model chooses read-only tools, never URLs or scope.
export const TOOL_NAMES=["line_profile","line_metrics","reference_coverage"] as const;
export type ToolName=typeof TOOL_NAMES[number];
export type EpisodeScope={id:string;line:string;date:string;direction:string;snapshot_sha256:string};
export type Trace={tool:ToolName;source_run:string;snapshot_sha256:string};
type Message=Record<string,unknown>;
type Completion=(body:Record<string,unknown>)=>Promise<unknown>;
type ReadTool=(name:ToolName)=>Promise<{data:unknown;trace:Trace}>;
export const tools=TOOL_NAMES.map((name,i)=>({type:"function",function:{name,description:["Consultar recorrência e frequência nominal na mesma linha/sentido.","Consultar métricas de intervalos curtos, longos, EWT e oferta comparável na mesma linha/data/sentido.","Consultar cobertura da referência nominal e motivos de ausência para a mesma linha/data."][i],parameters:{type:"object",properties:{},additionalProperties:false}}}));
function object(value:unknown):Record<string,unknown>{if(!value||typeof value!=="object"||Array.isArray(value))throw Error("invalid object");return value as Record<string,unknown>;}
function message(response:unknown):Message{const r=object(response);if(!Array.isArray(r.choices)||!r.choices.length)throw Error("no choice");return object(object(r.choices[0]).message);}
export async function investigate(context:unknown,complete:Completion,read:ReadTool){
 const messages:Message[]=[{role:"system",content:"Investigue um episódio histórico de ônibus. Escolha ferramentas necessárias para testar hipóteses. Use somente evidências retornadas; não afirme causa, infração, demanda, multa ou frota confirmada. Cite os nomes das ferramentas usadas. Diferencie ausência de dados de zero. EWT é diferença estimada com sinal em relação à referência nominal, não tempo de espera de passageiros. Oferta representa passagens por parada e traçado, não frota nem viagens. Recomende verificações e revisão humana."},{role:"user",content:JSON.stringify(context)}];
 const first=message(await complete({messages,tools,tool_choice:"required",max_tokens:350}));
 if(!Array.isArray(first.tool_calls)||first.tool_calls.length<1||first.tool_calls.length>3)throw Error("tool selection");
 const selected=new Set<ToolName>(),ids=new Set<string>();
 const calls=first.tool_calls.map(raw=>{const c=object(raw),f=object(c.function);if(c.type!=="function"||typeof c.id!=="string"||!c.id||c.id.length>200||ids.has(c.id)||typeof f.name!=="string"||!TOOL_NAMES.includes(f.name as ToolName)||selected.has(f.name as ToolName)||typeof f.arguments!=="string"||f.arguments.length>100||Object.keys(object(JSON.parse(f.arguments))).length)throw Error("invalid tool call");const name=f.name as ToolName;ids.add(c.id);selected.add(name);return {id:c.id,type:"function",function:{name,arguments:"{}"}};});
 const results=await Promise.all(calls.map(c=>read(c.function.name)));
 messages.push({role:"assistant",content:typeof first.content==="string"?first.content:null,tool_calls:calls});
 for(let i=0;i<calls.length;i++){const result=results[i];if(result.trace.tool!==calls[i].function.name)throw Error("trace mismatch");messages.push({role:"tool",tool_call_id:calls[i].id,content:JSON.stringify(result.data)});}
 const final=message(await complete({messages,tools,tool_choice:"none",max_tokens:650}));
 if(typeof final.content!=="string"||!final.content.trim()||final.content.length>6000||Array.isArray(final.tool_calls)&&final.tool_calls.length)throw Error("invalid conclusion");
 return {text:final.content,trace:results.map(r=>r.trace)};
}
const dayPattern=/^2026-11-(07|14|21)$/;
const shaPattern=/^[a-f0-9]{64}$/;
export function toolRequest(base:URL,scope:EpisodeScope,name:ToolName){
 if(!dayPattern.test(scope.date)||!["0","1"].includes(scope.direction)||!scope.line||scope.line.length>32||!shaPattern.test(scope.snapshot_sha256))throw Error("invalid scope");
 const path=name==="line_profile"?"line-profile":name==="line_metrics"?"detail/lines":"drilldown/coverage";
 const u=new URL("v1/operations/"+path,base);u.searchParams.set("line",scope.line);
 if(name==="line_metrics"){u.searchParams.set("day",scope.date);u.searchParams.set("direction",scope.direction);}
 return u;
}
export function projectTool(raw:unknown,scope:EpisodeScope,name:ToolName){
 const d=object(raw),kind=name==="line_profile"?"historical_line_profile":name==="line_metrics"?"cco_line_metrics":"cco_line_reference_coverage";
 if(d.kind!==kind||d.historical_only!==true||d.line!==scope.line||typeof d.source_run!=="string"||!/^https:\/\/github\.com\/devfelipenunes\/mobi-1565\/actions\/runs\/\d+$/.test(d.source_run)||typeof d.snapshot_sha256!=="string"||!shaPattern.test(d.snapshot_sha256))throw Error("incompatible evidence");
 let data:unknown;
 if(name==="line_profile"){
  if(d.snapshot_sha256!==scope.snapshot_sha256||!Array.isArray(d.groups)||d.groups.length!==6)throw Error("profile mismatch");
  const seen=new Set<string>();const rows=d.groups.map(raw=>{const x=object(raw),count=(v:unknown):v is number=>typeof v==="number"&&Number.isSafeInteger(v)&&v>=0;
   if(typeof x.date!=="string"||!dayPattern.test(x.date)||!["0","1"].includes(String(x.direction))||typeof x.direction!=="string"||!count(x.candidates)||!count(x.dual)||x.dual>x.candidates||!count(x.stops)||x.stops>x.candidates)throw Error("profile row");
   const k=x.date+"|"+x.direction;if(seen.has(k))throw Error("duplicate profile scope");seen.add(k);
   if(x.eligible_intervals===null){if(x.nominal_long_rate!==null)throw Error("unknown denominator");}
   else if(!count(x.eligible_intervals)||x.eligible_intervals<20||x.candidates>x.eligible_intervals||typeof x.nominal_long_rate!=="number"||!Number.isFinite(x.nominal_long_rate)||Math.abs(x.nominal_long_rate-x.candidates/x.eligible_intervals)>0.0001)throw Error("profile denominator");
   return {date:x.date,direction:x.direction,candidates:x.candidates,dual:x.dual,stops:x.stops,eligible_intervals:x.eligible_intervals,nominal_long_rate:x.nominal_long_rate};});
  data={scope:"line/direction, observed historical dates",rows:rows.filter(x=>x.direction===scope.direction),limitation:"Ranking denominator only for groups with >=20 eligible intervals; zero candidates does not establish regularity."};
 }else if(name==="line_metrics"){
  parseDetail(d,detailQuery(new URLSearchParams({view:"lines",line:scope.line,day:scope.date,direction:scope.direction,offset:"0"})));
  if(!Array.isArray(d.items)||d.items.length>1||d.total!==d.items.length)throw Error("metrics mismatch");
  data={scope:"line/day/direction",rows:d.items,limitations:d.limitations};
 }else{
  parseDrill(d,drillQuery(new URLSearchParams({view:"coverage",line:scope.line})));
  if(!Array.isArray(d.items)||new Set(d.items.map(x=>x.date)).size!==d.items.length)throw Error("coverage mismatch");
  data={scope:"line/day, both directions; not fleet completeness",rows:d.items.filter(x=>x.date===scope.date)};
 }
 if(JSON.stringify(data).length>12000)throw Error("evidence too large");
 return {data,trace:{tool:name,source_run:d.source_run,snapshot_sha256:d.snapshot_sha256}};
}
