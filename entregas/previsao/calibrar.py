"""Calibra c, dwell e w de prever.py nos 5 exemplos com saída conhecida."""
import sys, csv, collections, io, zipfile, statistics, itertools
sys.path.insert(0, sys.argv[1]); import prever as P
B = sys.argv[2]
with zipfile.ZipFile(B + "/referencias/gtfs_schedule.zip") as z, z.open("stops.txt") as f:
    pontos = {r["stop_id"]: (float(r["stop_lat"]), float(r["stop_lon"])) for r in csv.DictReader(io.TextIOWrapper(f, "utf-8-sig"))}
rows = []  # (T, t1, acc, sv, sl, k, obs)
for L in [629, 557, 483, 867, 863]:
    E = f"{B}/exemplos/linha-{L}"; gps, _ = P.le_gps([E + "/gps.jsonl.gz"])
    obs = collections.defaultdict(list)
    for r in csv.DictReader(open(E + "/chegadas-observadas.csv", encoding="utf-8")): obs[(r["id_veiculo"], r["stop_id"])].append(P.epoch(r["chegada_observada"]))
    g = collections.OrderedDict()
    for p in csv.DictReader(open(E + "/pedidos-de-previsao.csv", encoding="utf-8")): g.setdefault((p["feita_em"], p["id_veiculo"]), []).append(p)
    vl = collections.defaultdict(list); cache = {}
    for (fe, v), ps in g.items():
        T = P.epoch(fe); d = P.disponiveis(gps.get(v, []), T); cache[(fe, v)] = d; s = P.vel_recente(d)
        if s and d and T - d[-1][0] <= 300: vl[fe].append(s)
    med = {k: statistics.median(x) for k, x in vl.items()}
    for (fe, v), ps in g.items():
        T = P.epoch(fe); d = cache[(fe, v)]
        acc = 0; prev = None; t1 = None; sv = sl = None
        if d and T - d[-1][0] <= 600: t1, la, lo, _ = d[-1]; prev = (la, lo); sv = P.vel_recente(d); sl = med.get(fe)
        for k, p in enumerate(ps, 1):
            q = pontos.get(p["stop_id"])
            if prev and q: acc += P.hav(prev[0], prev[1], q[0], q[1]); prev = q
            o = [t for t in obs.get((v, p["stop_id"]), []) if T <= t <= T + 1200]
            if o: rows.append((T, t1, acc, sv, sl, k, o[0]))
print("pedidos com resposta:", len(rows))
def nota(c, dw, w, vmin=6, vmax=35):
    ok = 0
    for T, t1, acc, sv, sl, k, o in rows:
        if t1 is None: pr = T + 78 * k
        else:
            vs = [x for x in (sv, sl) if x]; s = (w * sv + (1 - w) * sl) if sv and sl else (vs[0] if vs else 15 / 3.6)
            s = min(max(s, vmin / 3.6), vmax / 3.6); pr = max(T, t1 + c * acc / s + dw * k)
        ok += abs(pr - o) <= 120
    return ok / len(rows)
best = max(((nota(c, dw, w), c, dw, w) for c in [0.5, 0.6, 0.7, 0.8, 0.9, 1.0] for dw in [0, 5, 10, 15] for w in [0, 0.3, 0.6, 1.0]))
print("melhor:", best)
c, dw, w = best[1:]
print("refino:", max(((nota(c2, d2, w2, vm), c2, d2, w2, vm) for c2 in [c - .05, c, c + .05] for d2 in [max(0, dw - 3), dw, dw + 3] for w2 in [w] for vm in [4, 6, 9])))
