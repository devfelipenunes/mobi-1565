"""Métricas de contrato calculáveis com dados abertos (sábado A, 10h às 11h10).
Gera proto/contrato.json: qualidade do dado (gate), frota em rua x planejada (T2),
desvio de traçado (T4) e quilometragem (IA aprox.) com faixas abaixo de 60% (IFPA aprox.)."""
import sys, json, csv, io, zipfile, collections, statistics
sys.path.insert(0, r"C:\Users\MiguelKlein\Downloads\pulso\pipeline")
from geo import Gtfs, le_gps
from eventos import trilhas

B = r"C:\Users\MiguelKlein\Downloads\builders-day-rio-dados\mobilidade"
GT = B + r"\referencias\gtfs_schedule.zip"
OUT = r"C:\Users\MIGUEL~1\AppData\Local\Temp\claude\44da74ab400bbee1\81a7e5b5-62ac-4b9d-89fd-652e7e94ac77\scratchpad\proto\contrato.json"
MET = json.load(open(r"C:\Users\MiguelKlein\Downloads\pulso\data\metricas-sabA.json", encoding="utf-8"))
OPS = ["Internorte", "Intersul", "Santa Cruz", "Transcarioca"]

g = Gtfs(GT)
seg = lambda h: sum(int(x) * m for x, m in zip(h.split(":"), (3600, 60, 1)))

# ---- frota planejada: soma, por sentido, de duração da viagem / intervalo, às 10h35 de sábado
z = zipfile.ZipFile(GT)
rd = lambda n: csv.DictReader(io.TextIOWrapper(z.open(n), "utf-8-sig"))
sab = {r["service_id"] for r in rd("calendar.txt") if r["saturday"] == "1"}
trips = {r["trip_id"]: r for r in rd("trips.txt") if r["service_id"] in sab}
T0 = seg("10:35:00")
freq = {}
for r in rd("frequencies.txt"):
    t = trips.get(r["trip_id"])
    if t and seg(r["start_time"]) <= T0 < seg(r["end_time"]):
        freq[r["trip_id"]] = int(r["headway_secs"])
dur = {}
for r in rd("stop_times.txt"):
    if r["trip_id"] in freq:
        a = seg(r["arrival_time"] or r["departure_time"])
        lo, hi = dur.get(r["trip_id"], (a, a))
        dur[r["trip_id"]] = (min(lo, a), max(hi, a))
frota_plan = collections.defaultdict(float)
vistos = set()
for tid, hw in freq.items():
    t = trips[tid]
    k = (t["shape_id"], hw)
    if k in vistos or tid not in dur:
        continue
    vistos.add(k)
    d = dur[tid][1] - dur[tid][0]
    if d > 0:
        frota_plan[t["trip_short_name"]] += d / hw

# ---- GPS
gps = le_gps([B + r"\caso-principal\gps-sabado-a.jsonl.xz"])
tmin = min(r.t for v in gps.values() for r in v)
tr = trilhas(gps, g)
op_linha = {l["servico"]: l["operadora"] for l in MET["linhas"]}

# qualidade: minutos com registro dentro do período ativo de cada veículo; registros sem linha/traçado
cob = collections.defaultdict(lambda: [0, 0]); sem = collections.defaultdict(lambda: [0, 0])
veic_min = collections.defaultdict(lambda: collections.defaultdict(set))
for vid, regs in gps.items():
    serv = collections.Counter(r.servico for r in regs if r.servico).most_common(1)
    op = op_linha.get(serv[0][0]) if serv else None
    mins = sorted({int(r.t // 60) for r in regs})
    if op:
        cob[op][0] += len(mins); cob[op][1] += mins[-1] - mins[0] + 1
        sem[op][0] += sum(1 for r in regs if not r.shape or r.shape not in g.shapes); sem[op][1] += len(regs)
    for r in regs:
        if r.servico:
            veic_min[r.servico][int(r.t // 60)].add(vid)

# desvio de traçado: pontos com traçado conhecido a mais de 60 m dele
dv = collections.defaultdict(lambda: [0, 0]); dvl = collections.defaultdict(lambda: [0, 0])
for vid, pts in tr.items():
    for p in pts:
        if p.off is None:
            continue
        op = op_linha.get(p.servico)
        fora = p.off > 60
        if op:
            dv[op][0] += fora; dv[op][1] += 1
        dvl[p.servico][0] += fora; dvl[p.servico][1] += 1

# frota observada: média de veículos distintos por minuto
frota_obs = {s: statistics.mean(len(v) for v in m.values()) for s, m in veic_min.items() if m}

# sentidos medíveis (>= 10 passagens) a partir das métricas
sentidos = collections.defaultdict(lambda: [0, 0])
for l in MET["linhas"]:
    for s in l.get("ewt_sentidos") or []:
        sentidos[l["operadora"]][0] += s.get("pontos", 0) >= 10; sentidos[l["operadora"]][1] += 1

ops, linhas = {}, {}
for op in OPS:
    L = [l for l in MET["linhas"] if l["operadora"] == op]
    kp = sum(l["km_planejado"] for l in L); kg = sum(min(l["km_gps"], l["km_planejado"]) for l in L)
    fp = sum(frota_plan.get(l["servico"], 0) for l in L); fo = sum(min(frota_obs.get(l["servico"], 0), frota_plan.get(l["servico"], 0) * 1.5) for l in L if frota_plan.get(l["servico"]))
    com_plan = [l for l in L if frota_plan.get(l["servico"], 0) >= 1]
    cobv = cob[op][0] / cob[op][1] if cob[op][1] else None
    semv = sem[op][0] / sem[op][1] if sem[op][1] else None
    sentv = sentidos[op][0] / sentidos[op][1] if sentidos[op][1] else None
    ops[op] = {
        "km_cumprimento": round(kg / kp, 3) if kp else None,
        "linhas": len(L),
        "linhas_abaixo_60": sum(1 for l in L if l["cumprimento"] < 0.6),
        "frota_plan": round(fp), "frota_obs": round(fo),
        "frota_pct": round(fo / sum(frota_plan.get(l["servico"], 0) for l in L if frota_plan.get(l["servico"])), 3) if fp else None,
        "linhas_frota_abaixo_80": sum(1 for l in com_plan if frota_obs.get(l["servico"], 0) < 0.8 * frota_plan[l["servico"]]),
        "linhas_com_frota_plan": len(com_plan),
        "desvio_pct": round(dv[op][0] / dv[op][1], 4) if dv[op][1] else None,
        "cobertura_min": round(cobv, 3) if cobv is not None else None,
        "sem_tracado_pct": round(semv, 3) if semv is not None else None,
        "sentidos_mediveis": round(sentv, 3) if sentv is not None else None,
    }
    o = ops[op]
    o["gate"] = "apto" if (o["cobertura_min"] or 0) >= 0.9 and (o["sem_tracado_pct"] or 1) <= 0.1 else ("atenção" if (o["cobertura_min"] or 0) >= 0.8 else "insuficiente")
for l in MET["linhas"]:
    s = l["servico"]
    if l["operadora"] in OPS:
        linhas[s] = {"km": l["cumprimento"], "fp": round(frota_plan.get(s, 0), 1), "fo": round(frota_obs.get(s, 0), 1),
                     "dv": round(dvl[s][0] / dvl[s][1], 3) if dvl[s][1] else None}
json.dump({"janela": "sábado A, 10h às 11h10", "operadoras": ops, "linhas": linhas}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
print(json.dumps(ops, ensure_ascii=False, indent=1))
tot_fp = sum(o["frota_plan"] for o in ops.values()); tot_fo = sum(o["frota_obs"] for o in ops.values())
print("rede frota", tot_fo, "/", tot_fp)
