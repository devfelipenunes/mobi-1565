"""Coleta minutos do ITS por ~8 min: tenta o minuto corrente e os 3 anteriores; guarda minutos com dados, paginando por cursor."""
import json, time, urllib.request, urllib.parse, datetime as dt
B = "https://its.mobilidade.rio/v1/geolocalizacao/veiculos"
def get(params):
    url = B + "?" + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "rio-integra-prototipo"}), timeout=60) as r:
        return json.load(r)
def minuto(m):
    regs, cur, alvo, st, descart = [], None, None, None, 0
    while True:
        d = get({"minuto_utc": m, "limit": 500, "cursor": cur})
        if alvo is None: alvo, st = d["minuto_utc"], d.get("providers_status")
        if d["minuto_utc"] != alvo: descart += 1
        else: regs += d["data"]
        cur = d.get("next_cursor")
        if not cur: break
    return {"minuto_utc": alvo, "providers_status": st, "paginas_descartadas": descart, "registros": regs}
got, log = {}, []
fim = time.time() + 480
while time.time() < fim and len(got) < 6:
    agora = dt.datetime.now(dt.timezone.utc).replace(second=0, microsecond=0)
    for k in (None, 1, 2, 3):
        m = None if k is None else (agora - dt.timedelta(minutes=k)).strftime("%Y-%m-%dT%H:%M:00Z")
        try:
            r = minuto(m)
        except Exception as e:
            log.append(f"{m} erro {e}"); continue
        n = len(r["registros"]); log.append(f"{r['minuto_utc']} {n} {r['providers_status']}")
        if n and (r["minuto_utc"] not in got or n > len(got[r["minuto_utc"]]["registros"])):
            got[r["minuto_utc"]] = r
    json.dump(list(got.values()), open("its_minutos.json", "w", encoding="utf-8"), ensure_ascii=False)
    open("its_log.txt", "w").write("\n".join(log[-60:]))
    time.sleep(15)
print("minutos com dados:", {k: len(v["registros"]) for k, v in got.items()})
