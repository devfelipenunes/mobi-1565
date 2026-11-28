"""Três métricas de baixo custo sobre o ITS ao vivo (ônibus/SPPO), a partir de its_minutos.json (its_poll.py).
1) cobertura do dado por fornecedor; 2) desvio de itinerário por operadora; 3) frota ativa por operadora.
Saída: ../proto/its.json. Prévia, não é apuração oficial."""
import json, csv, io, zipfile, math, collections, statistics, urllib.request, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(AQUI, "..", "proto", "its.json")
GT_URL = "https://dados.mobilidade.rio/gtfs/schedule"
GT_LOCAL = r"C:\Users\MiguelKlein\Downloads\builders-day-rio-dados\mobilidade\referencias\gtfs_schedule.zip"
AG = {"22002": "Intersul", "22003": "Internorte", "22004": "Transcarioca", "22005": "Santa Cruz", "20001": "MOBI-Rio"}

# GTFS: tenta o feed publicado; se falhar, usa a cópia do desafio
gtfs_fonte = GT_URL
try:
    with urllib.request.urlopen(urllib.request.Request(GT_URL, headers={"User-Agent": "rio-integra-prototipo"}), timeout=90) as r:
        z = zipfile.ZipFile(io.BytesIO(r.read()))
except Exception as e:
    print("GTFS publicado indisponível:", e, "; usando a cópia local do desafio")
    z, gtfs_fonte = zipfile.ZipFile(GT_LOCAL), "gtfs_schedule.zip do desafio (cópia local)"
rd = lambda n: csv.DictReader(io.TextIOWrapper(z.open(n), "utf-8-sig"))
ag_por_linha = collections.defaultdict(set)
for r in rd("routes.txt"):
    ag_por_linha[r["route_short_name"]].add(r["agency_id"])
pts = collections.defaultdict(list)
for r in rd("shapes.txt"):
    pts[r["shape_id"]].append((int(r["shape_pt_sequence"]), float(r["shape_pt_lat"]), float(r["shape_pt_lon"])))
import numpy as np
shapes = {}
for sid, p in pts.items():
    p.sort(); shapes[sid] = np.array([(la, lo) for _, la, lo in p])

def operadora(serv):
    a = ag_por_linha.get(serv or "")
    return AG.get(next(iter(a)), "outra") if a and len(a) == 1 else "não identificada"

R = 6371000.0
def dist_shape(lat, lon, shp):
    """Distância mínima (m) do ponto aos segmentos consecutivos do traçado (ordem de shape_pt_sequence), projeção equirretangular."""
    k = math.cos(math.radians(lat))
    ax, ay = shp[:-1, 1] * k, shp[:-1, 0]; bx, by = shp[1:, 1] * k, shp[1:, 0]
    px, py = lon * k, lat
    vx, vy = bx - ax, by - ay; L2 = vx * vx + vy * vy; L2[L2 == 0] = 1e-18
    t = np.clip(((px - ax) * vx + (py - ay) * vy) / L2, 0, 1)
    d = np.hypot(px - (ax + t * vx), py - (ay + t * vy)).min() if len(ax) else 1e9
    return math.radians(float(d)) * R

FONTE = sys.argv[3] if len(sys.argv) > 3 else "API ITS ao vivo (its.mobilidade.rio/v1/geolocalizacao/veiculos), filtro por datetime_servidor"
ENTRADA = sys.argv[1] if len(sys.argv) > 1 else "its_minutos.json"
OUT = sys.argv[2] if len(sys.argv) > 2 else OUT
mins = json.load(open(os.path.join(AQUI, ENTRADA), encoding="utf-8"))
regs = [dict(r, _min=m["minuto_utc"]) for m in mins for r in m["registros"]]
modos = collections.Counter((r.get("modo") or r.get("sistema") or "?") for r in regs)
# só ônibus SPPO: linha com operadora SPPO identificada ou sem identificação; exclui BRT/VLT se o campo existir
def eh_onibus(r):
    m = (r.get("modo") or "").lower(); s = (r.get("sistema") or "").lower()
    if m and m not in ("onibus", "ônibus", "bus"): return False
    if "brt" in s or "vlt" in s: return False
    return True
regs = [r for r in regs if eh_onibus(r)]
print("registros de ônibus:", len(regs), "minutos:", [m["minuto_utc"] for m in mins], "modos:", modos.most_common(5))

def tem(r, c):
    v = r.get(c)
    return v not in (None, "", "null")
# 1) cobertura por fornecedor
CAMPOS = ["servico", "shape_id", "sentido", "posicao", "fonte_velocidade", "qualidade_sinal", "fonte_posicao", "hdop"]
forn = collections.defaultdict(list)
for r in regs: forn[r.get("fornecedor") or "sem fornecedor"].append(r)
cob = {}
for f, L in sorted(forn.items(), key=lambda x: -len(x[1])):
    row = {"registros": len(L)}
    for c in CAMPOS:
        n = sum(1 for r in L if tem(r, "latitude") and tem(r, "longitude")) if c == "posicao" else sum(1 for r in L if tem(r, c))
        presente = any(c in r for r in L) if c != "posicao" else True
        row[c] = None if (not presente or n == 0) else round(n / len(L), 3)   # None = "sem dado do fornecedor"
    cob[f] = row

# 2) desvio de itinerário por operadora
dv = collections.defaultdict(list); sem_shape = collections.Counter()
for r in regs:
    if not (tem(r, "latitude") and tem(r, "longitude")): continue
    sid = r.get("shape_id")
    if not sid or sid not in shapes: sem_shape[operadora(r.get("servico"))] += 1; continue
    dv[operadora(r.get("servico"))].append(dist_shape(float(r["latitude"]), float(r["longitude"]), shapes[sid]))
def pct(v, q): v = sorted(v); return v[min(len(v) - 1, int(q * len(v)))] if v else None
desvio = {}
todos = [d for v in dv.values() for d in v]
for o, v in list(dv.items()) + [("Rede", todos)]:
    desvio[o] = {"n": len(v), "acima_60m": round(sum(1 for d in v if d > 60) / len(v), 3) if v else None,
                 "mediana_m": round(statistics.median(v)) if v else None, "p90_m": round(pct(v, .9)) if v else None}

# 3) frota ativa por operadora (veículos distintos por minuto)
pm = collections.defaultdict(lambda: collections.defaultdict(set)); jan = collections.defaultdict(set)
for r in regs:
    o = operadora(r.get("servico")); v = r.get("id_veiculo")
    if not v: continue
    pm[o][r["_min"]].add(v); jan[o].add(v)
frota = {o: {"distintos_janela": len(jan[o]), "media_por_minuto": round(statistics.mean(len(s) for s in pm[o].values()), 1),
             "por_minuto": {m: len(s) for m, s in sorted(pm[o].items())}} for o in jan}
ident = sum(1 for r in regs if operadora(r.get("servico")) not in ("não identificada",))
out = {"fonte": (FONTE if "FONTE" in globals() else "API ITS ao vivo (its.mobilidade.rio/v1/geolocalizacao/veiculos), filtro por datetime_servidor") + "; GTFS: " + gtfs_fonte,
       "minutos": [m["minuto_utc"] for m in mins], "providers_status": [m["providers_status"] for m in mins],
       "registros": len(regs), "pct_operadora_identificada": round(ident / len(regs), 3) if regs else None,
       "cobertura_fornecedor": cob, "desvio": desvio, "sem_shape_valido": dict(sem_shape), "frota": frota}
json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: out[k] for k in ("minutos", "registros", "pct_operadora_identificada")}, ensure_ascii=False))
print("COBERTURA", json.dumps(cob, ensure_ascii=False, indent=0))
print("DESVIO", json.dumps(desvio, ensure_ascii=False))
print("FROTA", json.dumps({o: {k: v[k] for k in ("distintos_janela", "media_por_minuto")} for o, v in frota.items()}, ensure_ascii=False))
