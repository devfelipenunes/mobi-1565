import {timingSafeEqual} from "node:crypto";
import {backendBase} from "../../../lib/backend-url.ts";
export const dynamic="force-dynamic";
import {investigate,toolRequest,projectTool,type EpisodeScope} from "../../../lib/cco-investigation-agent.ts";
export const maxDuration=30;
function authorized(req:Request,expected:string){const actual=req.headers.get("authorization")??"";const a=Buffer.from(actual),b=Buffer.from("Bearer "+expected);return expected.length>=32&&a.length===b.length&&timingSafeEqual(a,b);}
async function boundedBody(req:Request):Promise<string>{
 const length=req.headers.get("content-length");
 if(length!==null&&(!/^\d+$/.test(length)||Number(length)>512))throw Error("body size");
 if(!req.body)throw Error("missing body");
 const reader=req.body.getReader(),decoder=new TextDecoder("utf-8",{fatal:true});let size=0,text="";
 const deadline=AbortSignal.timeout(3000);
 const abort=()=>{void reader.cancel().catch(()=>{});};
 deadline.addEventListener("abort",abort,{once:true});
 try{while(true){const {done,value}=await reader.read();deadline.throwIfAborted();if(done)break;size+=value.byteLength;if(size>512)throw Error("body size");text+=decoder.decode(value,{stream:true});}return text+decoder.decode();}
 catch(error){await reader.cancel().catch(()=>{});throw error;}finally{deadline.removeEventListener("abort",abort);reader.releaseLock();}
}
export async function POST(req:Request){const send=(body:unknown,status=200)=>Response.json(body,{status,headers:{"Cache-Control":"no-store"}});try{
 const text=await boundedBody(req);const body=JSON.parse(text);if(!body||typeof body!=="object"||Object.keys(body).join(",")!=="id"||typeof body.id!=="string"||!/^[a-f0-9]{24}$/.test(body.id))return send({state:"invalid_request"},400);
 const base=backendBase();if(!base)return send({state:"unavailable"},503);const u=new URL("v1/operations/episode-guidance",base);u.searchParams.set("id",body.id);const r=await fetch(u,{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(4000)});if(!r.ok)return send({state:"unavailable"},r.status===404?404:502);const d=await r.json();if(d.id!==body.id||d.kind!=="episode_hypotheses"||d.historical_only!==true||!Array.isArray(d.hypotheses)||d.hypotheses.length!==3||d.conclusion!=="human_review_required")return send({state:"invalid_evidence"},502);
 const context={id:d.id,date:d.date,line:d.line,direction:d.direction,observations:d.observations,nearby_lines:d.nearby_lines,recurrence_days:d.recurrence_days,hypotheses:d.hypotheses.map((h:{code:string;level:string;evidence:string;action:string})=>({code:h.code,level:h.level,evidence:h.evidence,action:h.action}))};
 const fallback=(reason:string)=>send({mode:"rules",id:d.id,snapshot_sha256:d.snapshot_sha256,reason,text:context.hypotheses.map((h:{evidence:string;action:string})=>h.evidence+" "+h.action).join("\n\n")});
 const access=process.env.CCO_ANALYSIS_TOKEN??"",apiKey=process.env.AI_GATEWAY_API_KEY,model=process.env.CCO_ANALYSIS_MODEL;
 if(!access||!apiKey||!model||!/^anthropic\/[a-z0-9.-]+$/.test(model)||!authorized(req,access))return fallback("IA não habilitada ou acesso autorizado ausente");
 try{
 const scope:EpisodeScope={id:d.id,line:d.line,date:d.date,direction:d.direction,snapshot_sha256:d.snapshot_sha256};
 const deadline=AbortSignal.timeout(22000);
 const result=await investigate(context,async payload=>{
  const response=await fetch("https://ai-gateway.vercel.sh/v1/chat/completions",{method:"POST",headers:{Authorization:"Bearer "+apiKey,"Content-Type":"application/json"},body:JSON.stringify({model,...payload}),signal:AbortSignal.any([deadline,AbortSignal.timeout(8500)])});
  if(!response.ok)throw Error("gateway");return response.json();
 },async name=>{
  const response=await fetch(toolRequest(base,scope,name),{cache:"no-store",redirect:"error",signal:AbortSignal.any([deadline,AbortSignal.timeout(4000)])});
  if(!response.ok)throw Error("tool unavailable");return projectTool(await response.json(),scope,name);
 });
 return send({mode:"ai",id:d.id,snapshot_sha256:d.snapshot_sha256,text:result.text,trace:result.trace,reason:"Investigação assistida por ferramentas, sujeita a revisão humana"});
 }catch{return fallback("Investigação com IA indisponível ou evidência incompatível");}
 }catch{return send({state:"invalid_or_unavailable"},400);}}
