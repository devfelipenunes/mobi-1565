"""Manager chat: LLM with read-only tools over the historical evidence. No mutations, no auth."""
import json,logging,os,re,urllib.request
from functools import lru_cache
from pathlib import Path
from typing import Literal,Optional
from fastapi import APIRouter,HTTPException
from pydantic import BaseModel,Field,field_validator
from .investigation import page
from .line_catalog import CATALOG
from . import cco_intelligence as intel

logger=logging.getLogger("mobility.chat")
router=APIRouter(prefix="/v1/operations")
DAYS=("2026-11-07","2026-11-14","2026-11-21")
MAX_TOOL_ROUNDS=5
MAX_TOOL_CHARS=7000

class Msg(BaseModel):
    role:Literal["user","assistant"]
    content:str=Field(min_length=1,max_length=2000)
class Ctx(BaseModel):
    line:Optional[str]=Field(default=None,max_length=32)
    day:Optional[Literal["2026-11-07","2026-11-14","2026-11-21"]]=None
    direction:Optional[Literal["0","1"]]=None
    episode_id:Optional[str]=Field(default=None,pattern="^[a-f0-9]{24}$")
class ChatIn(BaseModel):
    messages:list[Msg]=Field(min_length=1,max_length=12)
    context:Ctx=Ctx()
    @field_validator("messages")
    @classmethod
    def last_is_user(cls,v):
        if v[-1].role!="user":raise ValueError("last message must be from user")
        return v

SYSTEM="""Você é o assistente do Rio Integra, apoio ao gestor da prefeitura no CCO de ônibus do Rio.
Regras:
- Português do Brasil, linguagem simples, sem travessão. Comece pela resposta direta em uma frase; no máximo 4 itens curtos com "-" se precisar listar.
- Ao citar uma linha escreva "linha 721".
- Use SOMENTE números devolvidos pelas ferramentas, sempre com unidade. Se o dado não existir, diga que não está disponível. Nunca invente linha, operadora ou número.
- Os dados são históricos: três sábados (7, 14 e 21/11/2026, 10h às 11h30) e registros oficiais de agosto, que não são comparáveis aos de novembro. Não há monitoramento ao vivo; deixe isso claro quando perguntarem "agora".
- Candidatos e episódios são indícios a verificar, nunca ocorrência confirmada, infração, multa ou causa comprovada. Hipóteses de causa só como possibilidades, com a evidência que as sustenta.
- Taxa de intervalos longos só vale com 20 ou mais intervalos elegíveis. Zero candidatos não prova regularidade.
- Você não aprova, não envia aviso e não decide nada: quem decide é o gestor. Quando fizer sentido, termine com o próximo passo de verificação.
- Use as ferramentas para consultar dados; use open_line quando o gestor pedir para ver ou mostrar uma linha. Só diga que abriu uma linha na tela se de fato chamou open_line nesta resposta.
Contexto da tela do gestor (pode estar vazio): """

@lru_cache(maxsize=1)
def _known_lines():
    return frozenset(r[1] for r in CATALOG["rows"])

# ---------- tools ----------
def _http(e:HTTPException):return {"error":str(e.detail),"status":e.status_code}
def _line(a):
    return intel.line_profile(line=str(a["line"])[:32])
def _rank(a):
    rows=page("rankings",limit=100,day=a.get("day"),line=a.get("line"),direction=a.get("direction"))["items"] if a.get("line") else None
    if rows is None:
        rows=[];off=0
        while True:
            p=page("rankings",offset=off,limit=100,day=a.get("day"),direction=a.get("direction"))
            rows+=p["items"]
            if not p["has_more"]:break
            off+=100
    rows=[r for r in rows if r["eligible_intervals"]>=20]
    rows.sort(key=lambda r:(-r["nominal_long_rate"],r["line"]))
    lim=max(1,min(int(a.get("limit",10)),20))
    return {"note":"taxa de intervalos nominais longos, só grupos com >=20 intervalos elegíveis; indício, não ocorrência confirmada","total_groups":len(rows),"items":rows[:lim]}
def _eps(a):
    p=page("episodes",limit=100,day=a.get("day"),line=a.get("line"),direction=a.get("direction"),kind="nominal_long")
    lim=max(1,min(int(a.get("limit",10)),20))
    return {"total":p["total"],"items":p["items"][:lim],"note":"episódios são indícios a verificar; support indica apoio histórico da revisão"}
TOOLS={
 "line_profile":(_line,"Perfil histórico de uma linha: rotas, candidatos e taxa por data e sentido.",{"line":{"type":"string","description":"número da linha, ex.: 721"}},["line"]),
 "list_rankings":(_rank,"Ranking das linhas/sentidos/datas com maior taxa de intervalos longos (nominal). Filtros opcionais.",{"day":{"type":"string","enum":list(DAYS)},"direction":{"type":"string","enum":["0","1"]},"line":{"type":"string"},"limit":{"type":"integer"}},[]),
 "list_episodes":(_eps,"Episódios (conjuntos de intervalos longos) detectados, com apoio histórico. Filtros opcionais.",{"day":{"type":"string","enum":list(DAYS)},"line":{"type":"string"},"direction":{"type":"string","enum":["0","1"]},"limit":{"type":"integer"}},[]),
 "episode_guidance":(lambda a:intel.episode_guidance(id=str(a["id"])),"Hipóteses de causa (corredor compartilhado, recorrência) de um episódio, com a evidência de cada uma.",{"id":{"type":"string","description":"id de 24 hex do episódio"}},["id"]),
 "review_guidance":(lambda a:intel.review_guidance(id=str(a["id"])),"Checklist de revisão de um candidato (intervalo observado, nominal, mediana anterior).",{"id":{"type":"string","description":"id de 24 hex do candidato"}},["id"]),
 "planning_profile":(lambda a:intel.planning_profile(line=str(a["line"]),day=str(a["day"]),direction=str(a["direction"])),"Perfil de planejamento de uma linha em um dia e sentido: mediana dos intervalos candidatos e passos de verificação.",{"line":{"type":"string"},"day":{"type":"string","enum":list(DAYS)},"direction":{"type":"string","enum":["0","1"]}},["line","day","direction"]),
 "operator_summary":(lambda a:intel.operator_summary(),"Resumo oficial por consórcio (agosto de 2026): viagens planejadas e realizadas. Não comparável ao replay de novembro.",{},[]),
 "open_line":(None,"Mostra a linha na tela do gestor.",{"line":{"type":"string"}},["line"]),
}
def _spec():
    return [{"type":"function","function":{"name":n,"description":d,"parameters":{"type":"object","properties":p,"required":r}}} for n,(f,d,p,r) in TOOLS.items()]
def run_tool(name,args,actions):
    if name not in TOOLS or not isinstance(args,dict):return {"error":"ferramenta inválida"}
    try:
        if name=="open_line":
            line=str(args.get("line",""))[:32]
            if not line:return {"error":"linha ausente"}
            actions.append({"type":"open_line","line":line});return {"ok":True}
        return TOOLS[name][0](args)
    except HTTPException as e:return _http(e)
    except (KeyError,ValueError,TypeError):return {"error":"argumentos inválidos"}

# ---------- LLM ----------
def _env_files():
    root=Path(__file__).resolve().parents[3]
    # .env.local before .env (first value wins); repo root, apps/api and apps/web.
    return [d/n for d in (root,root/"apps"/"api",root/"apps"/"web") for n in (".env.local",".env")]
def _load_env():
    for p in _env_files():
        try:
            for ln in p.read_text(encoding="utf-8-sig").splitlines():
                m=re.match(r"\s*([A-Z_][A-Z0-9_]*)\s*=\s*(.*?)\s*$",ln)
                if m and not ln.lstrip().startswith("#"):os.environ.setdefault(m.group(1),m.group(2).strip("'\""))
        except OSError:pass
def _cfg():
    _load_env()
    key=os.environ.get("LLM_API_KEY") or os.environ.get("DEEPSEEK_API_KEY")
    base=(os.environ.get("LLM_BASE_URL") or "https://api.deepseek.com").rstrip("/")
    return key,base,os.environ.get("LLM_MODEL") or "deepseek-chat"
def _complete(key,base,model,messages):
    body=json.dumps({"model":model,"messages":messages,"tools":_spec(),"temperature":0.2,"max_tokens":900}).encode()
    req=urllib.request.Request(base+"/chat/completions",data=body,headers={"Content-Type":"application/json","Authorization":"Bearer "+key})
    with urllib.request.urlopen(req,timeout=40) as r:return json.loads(r.read(2_000_000))["choices"][0]["message"]
def ask_llm(msgs,ctx):
    key,base,model=_cfg()
    if not key:raise RuntimeError("no key")
    c={k:v for k,v in ctx.model_dump().items() if v}
    messages=[{"role":"system","content":SYSTEM+(json.dumps(c,ensure_ascii=False) if c else "vazio")}]+[m.model_dump() for m in msgs]
    used,actions=[],[]
    for _ in range(MAX_TOOL_ROUNDS+1):
        m=_complete(key,base,model,messages)
        calls=m.get("tool_calls") or []
        if not calls:return {"answer":(m.get("content") or "").strip() or "Não consegui responder agora.","mode":"llm","model":model,"tools_used":used,"actions":actions}
        messages.append({"role":"assistant","content":m.get("content") or "","tool_calls":calls})
        for tc in calls:
            name=tc["function"]["name"]
            try:args=json.loads(tc["function"].get("arguments") or "{}")
            except ValueError:args={}
            used.append({"name":name,"args":args if isinstance(args,dict) else {}})
            out=json.dumps(run_tool(name,args,actions),ensure_ascii=False,default=str)
            if len(out)>MAX_TOOL_CHARS:out=out[:MAX_TOOL_CHARS]+"…(truncado)"
            messages.append({"role":"tool","tool_call_id":tc["id"],"content":out})
    messages.append({"role":"user","content":"Responda agora com o que já consultou."})
    m=_complete(key,base,model,[x for x in messages])
    return {"answer":(m.get("content") or "Não consegui concluir a consulta.").strip(),"mode":"llm","model":model,"tools_used":used,"actions":actions}

# ---------- deterministic fallback ----------
def _fmt(x):return "sem dado" if x is None else f"{x*100:.0f}%"
def local_answer(text,ctx):
    t=text.lower();actions=[];used=[]
    cand=re.findall(r"\b[A-Za-z]{0,4}\d{1,4}[A-Za-z]?\b",text)
    line=next((c for c in cand if c in _known_lines()),None) or ctx.line
    if line and line in _known_lines():
        p=intel.line_profile(line=line);used.append({"name":"line_profile","args":{"line":line}})
        if re.search(r"mostr|mapa|abr|ver ",t):actions.append({"type":"open_line","line":line})
        g=[x for x in p["groups"] if x["eligible_intervals"]]
        rows="\n".join(f"- {x['date']} sentido {x['direction']}: {_fmt(x['nominal_long_rate'])} de intervalos longos em {x['eligible_intervals']} elegíveis, {x['candidates']} candidatos" for x in g) or "- sem grupo com intervalos elegíveis suficientes"
        return {"answer":f"Linha {line}: {len(p['routes'])} rota(s) no catálogo. Indícios históricos por data e sentido:\n{rows}\nSão indícios a verificar, não ocorrências confirmadas.","tools_used":used,"actions":actions}
    if re.search(r"operadora|empresa|cons[óo]rcio",t):
        p=intel.operator_summary();used.append({"name":"operator_summary","args":{}})
        rows="\n".join(f"- {i['consortium']}: {i['performed']} de {i['planned']} viagens realizadas (agosto)" for i in p["items"])
        return {"answer":"Resumo oficial por consórcio (agosto, não comparável ao replay de novembro):\n"+rows,"tools_used":used,"actions":actions}
    r=_rank({"limit":5});used.append({"name":"list_rankings","args":{"limit":5}})
    rows="\n".join(f"- linha {x['line']} sentido {x['direction_id']} em {x['date']}: {_fmt(x['nominal_long_rate'])} de intervalos longos ({x['eligible_intervals']} elegíveis)" for x in r["items"])
    return {"answer":"Maiores taxas de intervalos longos no replay histórico:\n"+rows+"\nSão indícios a verificar; não há dado ao vivo.","tools_used":used,"actions":actions}

@router.post("/chat")
def chat(body:ChatIn):
    try:
        out=ask_llm(body.messages,body.context);out.setdefault("notice",None)
        return out
    except Exception as e:
        no_key=isinstance(e,RuntimeError)
        if not no_key:logger.warning("chat llm failure: %s",type(e).__name__)
        try:out=local_answer(body.messages[-1].content,body.context)
        except Exception:
            logger.exception("chat local failure");raise HTTPException(502,"chat unavailable")
        return {**out,"mode":"local","model":None,"notice":"IA não configurada; resposta montada direto dos dados." if no_key else "IA indisponível agora; resposta montada direto dos dados."}
