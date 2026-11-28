#!/usr/bin/env python3
"""Previsão de chegada do Rio Integra (Nível 1).

Uso:
    python3 prever.py --gps gps.jsonl.xz [...] --gtfs gtfs_schedule.zip \
        --pedidos pedidos-de-previsao.csv --saida previsoes.csv [--c 0.7 --dwell 15 --w 0.3]

Para cada (feita_em, veículo), os pedidos listam os próximos pontos na ordem do trajeto.
  1. Última posição disponível do veículo em feita_em (mesma regra de corte do desafio:
     datetime < feita_em e minuto_utc < feita_em).
  2. Distância ao longo da cadeia de pontos: posição -> ponto 1 -> ponto 2 -> ... (haversine).
  3. Velocidade: mistura da velocidade recente do veículo (caminho percorrido nos últimos
     10 min) com a mediana da linha no mesmo instante, limitada entre 6 e 35 km/h.
  4. chegada = último registro + c * distância / velocidade + dwell * pontos à frente.
c, dwell e w calibrados nos 5 exemplos com saída conhecida (calibrar.py): 68,6% dentro de 2 min
em 4.195 pedidos com resposta, contra ~40% da linha de base oficial nesses exemplos.
Sem posição recente: regra de bolso de 1,3 min por ponto à frente, nunca em branco.
"""
import argparse, bisect, collections, csv, datetime as dt, gzip, io, json, lzma, math, statistics, zipfile

def abre(c):
    if c.endswith(".xz"): return lzma.open(c, "rt", encoding="utf-8")
    if c.endswith(".gz"): return gzip.open(c, "rt", encoding="utf-8")
    return open(c, encoding="utf-8")

def epoch(s):
    try:
        x = float(s); return x / 1000 if x > 1e11 else x
    except ValueError:
        return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()

def iso(t): return dt.datetime.fromtimestamp(round(t), dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def hav(a, b, c, d):
    p1, p2 = math.radians(a), math.radians(c)
    x = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(d - b) / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(x))

def le_gps(caminhos):
    tr = collections.defaultdict(list); linha = {}
    for c in caminhos:
        with abre(c) as f:
            for l in f:
                o = json.loads(l); m = epoch(o["minuto_utc"])
                for r in o["registros"]:
                    if r.get("latitude") is None or not r.get("datetime"): continue
                    t = epoch(r["datetime"])
                    if t < m - 600 or t > m + 120: continue
                    tr[r["id_veiculo"]].append((t, r["latitude"], r["longitude"], m))
                    if r.get("servico"): linha[r["id_veiculo"]] = str(r["servico"])
    for v in tr.values(): v.sort()
    return tr, linha

def disponiveis(tr, T, janela=1200):
    return [r for r in tr[max(0, bisect.bisect_left(tr, (T - janela,))):bisect.bisect_left(tr, (T,))] if r[3] < T]

def vel_recente(d, seg=600):
    if len(d) < 2: return None
    t1 = d[-1][0]; pts = [r for r in d if r[0] >= t1 - seg]
    if len(pts) < 2 or pts[-1][0] - pts[0][0] < 120: return None
    L = sum(hav(a[1], a[2], b[1], b[2]) for a, b in zip(pts, pts[1:]) if hav(a[1], a[2], b[1], b[2]) > 15)
    return L / (pts[-1][0] - pts[0][0])

def prever(gps_paths, gtfs, pedidos, saida, c=0.7, dwell=15.0, w=0.3):
    with zipfile.ZipFile(gtfs) as z, z.open("stops.txt") as f:
        pontos = {r["stop_id"]: (float(r["stop_lat"]), float(r["stop_lon"])) for r in csv.DictReader(io.TextIOWrapper(f, "utf-8-sig"))}
    gps, _ = le_gps(gps_paths)
    with open(pedidos, newline="", encoding="utf-8-sig") as f: ped = list(csv.DictReader(f))
    grupos = collections.OrderedDict()
    for p in ped: grupos.setdefault((p["feita_em"], p["id_veiculo"]), []).append(p)
    # velocidade mediana por linha e instante
    vl = collections.defaultdict(list); cache = {}
    for (fe, v), ps in grupos.items():
        T = epoch(fe); d = disponiveis(gps.get(v, []), T); cache[(fe, v)] = d
        s = vel_recente(d)
        if s and d and T - d[-1][0] <= 300: vl[(fe, ps[0]["servico"])].append(s)
    med = {k: statistics.median(x) for k, x in vl.items() if x}
    out = []; fallback = 0
    for (fe, v), ps in grupos.items():
        T = epoch(fe); d = cache[(fe, v)]
        if d and T - d[-1][0] <= 600:
            t1, la, lo, _ = d[-1]
            sv = vel_recente(d); sl = med.get((fe, ps[0]["servico"]))
            vs = [x for x in (sv, sl) if x]
            s = (w * sv + (1 - w) * sl) if sv and sl else (vs[0] if vs else 15 / 3.6)
            s = min(max(s, 6 / 3.6), 35 / 3.6)
            acc = 0.0; prev = (la, lo)
            for k, p in enumerate(ps, 1):
                q = pontos.get(p["stop_id"])
                if q: acc += hav(prev[0], prev[1], q[0], q[1]); prev = q
                out.append((fe, v, p["stop_id"], iso(max(T, t1 + c * acc / s + dwell * k))))
        else:
            fallback += len(ps)
            for k, p in enumerate(ps, 1): out.append((fe, v, p["stop_id"], iso(T + 78 * k)))
    with open(saida, "w", newline="", encoding="utf-8") as g:
        wr = csv.writer(g); wr.writerow(["feita_em", "id_veiculo", "stop_id", "chegada_prevista"]); wr.writerows(out)
    return len(out), fallback

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--gps", nargs="+", required=True); ap.add_argument("--gtfs", required=True)
    ap.add_argument("--pedidos", required=True); ap.add_argument("--saida", default="previsoes.csv")
    ap.add_argument("--c", type=float, default=0.7); ap.add_argument("--dwell", type=float, default=15.0); ap.add_argument("--w", type=float, default=0.3)
    a = ap.parse_args()
    n, fb = prever(a.gps, a.gtfs, a.pedidos, a.saida, a.c, a.dwell, a.w)
    print(f"{n} previsões em {a.saida} ({fb} pela regra de bolso, nenhuma em branco)")
