import json, csv, io, zipfile, math, collections
SP = r"C:\Users\MIGUEL~1\AppData\Local\Temp\claude\44da74ab400bbee1\81a7e5b5-62ac-4b9d-89fd-652e7e94ac77\scratchpad"
z = zipfile.ZipFile(r"C:\Users\MiguelKlein\Downloads\builders-day-rio-dados\mobilidade\referencias\gtfs_schedule.zip")
def rd(n): return csv.DictReader(io.TextIOWrapper(z.open(n), encoding="utf-8-sig"))
LAT0 = -22.9; KX = 111320 * math.cos(math.radians(LAT0)); KY = 110540
def m(lon, lat): return (lon * KX, lat * KY)
def sec(t): h, mi, s = map(int, t.split(":")); return h * 3600 + mi * 60 + s

# --- oferta no pico (dia útil, 7h às 8h) por viagem-modelo
H0, H1 = 7 * 3600, 8 * 3600
routes = {r["route_id"]: r["route_short_name"] for r in rd("routes.txt")}
trips = {}
for r in rd("trips.txt"):
    if r["service_id"].startswith("U"): trips[r["trip_id"]] = routes.get(r["route_id"], "?")
dep = collections.Counter()
for r in rd("frequencies.txt"):
    if r["trip_id"] not in trips: continue
    a, b = sec(r["start_time"]), sec(r["end_time"]); ov = max(0, min(b, H1) - max(a, H0))
    if ov: dep[r["trip_id"]] += ov / int(r["headway_secs"])
stops = {}
for r in rd("stops.txt"):
    try: stops[r["stop_id"]] = (float(r["stop_lon"]), float(r["stop_lat"]), r["stop_name"])
    except: pass
stop_trips = collections.defaultdict(set)
for r in rd("stop_times.txt"):
    t = r["trip_id"]
    if t in dep: stop_trips[r["stop_id"]].add(t)
of_stop = {s: sum(dep[t] for t in ts) for s, ts in stop_trips.items()}
servidas = [s for s in stop_trips if s in stops]
print("paradas servidas no pico:", len(servidas))

# grade
G = 400.0
grid = collections.defaultdict(list)
for s in servidas:
    x, y = m(stops[s][0], stops[s][1]); grid[(int(x // G), int(y // G))].append((s, x, y))
def perto(x, y, R):
    out = []
    for i in range(int((x - R) // G), int((x + R) // G) + 1):
        for j in range(int((y - R) // G), int((y + R) // G) + 1):
            out += grid.get((i, j), [])
    return out

def segd(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)
def inside(px, py, ring):
    c = False; n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % n]
        if (y1 > py) != (y2 > py) and px < (x2 - x1) * (py - y1) / (y2 - y1) + x1: c = not c
    return c

hubs = [(s, *m(stops[s][0], stops[s][1])) for s in servidas if of_stop[s] >= 40]
print("hubs (>=40 ônibus/h):", len(hubs))

fav = json.load(open(SP + r"\fav\fav2022.geojson", encoding="utf-8"))
out = []
for f in fav["features"]:
    p, g = f["properties"], f["geometry"]
    if not g: continue
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    rings = [poly[0] for poly in polys if poly and len(poly[0]) >= 4]
    if not rings: continue
    mr = [[m(x, y) for x, y in r] for r in rings]
    allp = [q for r in mr for q in r]
    # centroide pela área do maior anel
    big = max(mr, key=len); A = cx = cy = 0
    for i in range(len(big) - 1):
        x1, y1 = big[i]; x2, y2 = big[i + 1]; c = x1 * y2 - x2 * y1; A += c; cx += (x1 + x2) * c; cy += (y1 + y2) * c
    if abs(A) < 1e-6: cx, cy = sum(q[0] for q in big) / len(big), sum(q[1] for q in big) / len(big)
    else: cx, cy = cx / (3 * A), cy / (3 * A)
    xs = [q[0] for q in allp]; ys = [q[1] for q in allp]
    R = max(max(xs) - min(xs), max(ys) - min(ys)) / 2 + 300
    cand = perto(cx, cy, R + 600)
    near, trips_near, dmin, smin = [], set(), 1e9, None
    for s, x, y in cand:
        dc = math.hypot(x - cx, y - cy)
        if dc < dmin: dmin, smin = dc, s
        ins = any(inside(x, y, r) for r in mr)
        d = 0 if ins else min(segd(x, y, *r[i], *r[i + 1]) for r in mr for i in range(len(r) - 1))
        if d <= 300: near.append((s, x, y, d)); trips_near |= stop_trips[s]
    of = round(sum(dep[t] for t in trips_near), 1)
    linhas = sorted({trips[t] for t in trips_near})
    pop = p.get("pop_sabren") or 0
    if not near: cls = "sem"
    elif of < 6 or dmin > 600: cls = "fraco"
    else: cls = "ok"
    hub = None
    if cls != "ok" and hubs:
        best = min(hubs, key=lambda h: math.hypot(h[1] - cx, h[2] - cy) / (1 + of_stop[h[0]] / 200))
        dk = math.hypot(best[1] - cx, best[2] - cy) * 1.4 / 1000
        ciclo = 2 * dk / 14 * 60 + 8  # 14 km/h em ladeira + 8 min de terminal
        frota = max(2, math.ceil(ciclo / 10))  # um micro-ônibus a cada 10 min
        hub = {"s": stops[best[0]][2], "c": [round(stops[best[0]][0], 5), round(stops[best[0]][1], 5)], "of": round(of_stop[best[0]]), "km": round(dk, 1), "ciclo": round(ciclo), "frota": frota}
    toll = lambda x, y: [round(x / KX, 5), round(y / KY, 5)]
    near.sort(key=lambda t: t[3])
    out.append({
        "id": p["cod_favela"], "n": p["nome"], "cx": p.get("complexo") or "", "b": p.get("bairro") or "", "ap": p.get("cod_ap"),
        "pop": pop, "dom": p.get("dom_sabren") or 0, "upp": bool(p.get("upp")),
        "r": [[round(v, 5) for xy in r for v in xy] for r in rings],
        "c": toll(cx, cy), "dp": round(dmin) if dmin < 1e8 else None, "of": of, "nl": len(linhas), "ln": linhas[:12],
        "pts": [[round(stops[s][0], 5), round(stops[s][1], 5), round(of_stop[s])] for s, _, _, _ in near[:14]],
        "cls": cls, "hub": hub})
pop = sum(f["pop"] for f in out)
res = {k: (sum(1 for f in out if f["cls"] == k), sum(f["pop"] for f in out if f["cls"] == k)) for k in ("sem", "fraco", "ok")}
print("favelas", len(out), "pop", pop, res)
json.dump({"fonte": "SABREN/IPP, limites 2022, população do Censo 2022; oferta: GTFS dia útil 7h-8h", "favelas": out}, open(SP + r"\proto\favelas.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
top = sorted([f for f in out if f["cls"] != "ok"], key=lambda f: -f["pop"])[:12]
for f in top: print(f["n"], f["b"], f["pop"], f["cls"], f["dp"], f["of"], f["hub"] and (f["hub"]["s"], f["hub"]["km"], f["hub"]["frota"]))
