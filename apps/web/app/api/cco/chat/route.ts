import {backendBase} from "../../../lib/backend-url.ts";
export const dynamic="force-dynamic";
export const maxDuration=60;
const DAYS=["2026-11-07","2026-11-14","2026-11-21"];
const send=(body:unknown,status:number)=>Response.json(body,{status,headers:{"Cache-Control":"no-store"}});
const isObj=(x:unknown):x is Record<string,unknown>=>!!x&&typeof x==="object"&&!Array.isArray(x);
export async function POST(req:Request){
 let b:unknown;
 try{const raw=await req.text();if(raw.length>40000)return send({state:"invalid_filter"},400);b=JSON.parse(raw);}catch{return send({state:"invalid_filter"},400);}
 if(!isObj(b)||!Array.isArray(b.messages)||b.messages.length<1||b.messages.length>12)return send({state:"invalid_filter"},400);
 const messages=[];
 for(const m of b.messages){if(!isObj(m)||(m.role!=="user"&&m.role!=="assistant")||typeof m.content!=="string"||!m.content.trim()||m.content.length>2000)return send({state:"invalid_filter"},400);messages.push({role:m.role,content:m.content});}
 if(messages[messages.length-1].role!=="user")return send({state:"invalid_filter"},400);
 const c=isObj(b.context)?b.context:{};const context:Record<string,string>={};
 // Screen filter text goes into the model prompt: forward only a line code, drop anything else.
 if(typeof c.line==="string"&&/^[A-Za-z0-9]{1,12}$/.test(c.line.trim()))context.line=c.line.trim();
 if(typeof c.day==="string"&&DAYS.includes(c.day))context.day=c.day;
 if(c.direction==="0"||c.direction==="1")context.direction=c.direction;
 if(typeof c.episode_id==="string"&&/^[a-f0-9]{24}$/.test(c.episode_id))context.episode_id=c.episode_id;
 try{
  const base=backendBase();if(!base)return send({state:"not_configured"},503);
  const r=await fetch(new URL("v1/operations/chat",base),{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({messages,context}),signal:AbortSignal.timeout(55000),cache:"no-store",redirect:"error"});
  if(!r.ok)return send({state:"unavailable"},r.status===422?400:502);
  const d=await r.json();
  if(!isObj(d)||typeof d.answer!=="string"||(d.mode!=="llm"&&d.mode!=="local")||!Array.isArray(d.tools_used)||!Array.isArray(d.actions))throw Error("contract");
  const actions=d.actions.filter((a:unknown)=>isObj(a)&&a.type==="open_line"&&typeof a.line==="string"&&a.line.length<=32).map((a:any)=>({type:"open_line",line:a.line}));
  return send({answer:d.answer,mode:d.mode,model:typeof d.model==="string"?d.model:null,tools_used:d.tools_used.filter(isObj).slice(0,40).map((t:any)=>({name:String(t.name).slice(0,64),endpoints:Array.isArray(t.endpoints)?t.endpoints.filter((e:unknown)=>typeof e==="string").slice(0,8).map((e:string)=>e.slice(0,300)):[]})),actions,api_calls:Array.isArray(d.api_calls)?d.api_calls.filter(isObj).slice(0,40).map(c=>({endpoint:typeof c.endpoint==="string"?c.endpoint.slice(0,300):"",status:typeof c.status==="number"?c.status:0,source_run:typeof c.source_run==="string"?c.source_run.slice(0,300):undefined,snapshot_sha256:typeof c.snapshot_sha256==="string"?c.snapshot_sha256.slice(0,64):undefined})):[],notice:typeof d.notice==="string"?d.notice:null},200);
 }catch{return send({state:"unavailable"},502);}
}
