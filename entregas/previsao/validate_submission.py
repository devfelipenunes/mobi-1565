"""Check optional prediction submission against pinned public request files, never answers."""
import csv, hashlib, io, urllib.request
from datetime import datetime
from pathlib import Path
REF="139182afbfeaef3d177d5683d6d19c7adf4ab48d"
FILES={"principal":(42480,"2137554d56a575843bcb0a8263283e636cf8d363"),"adicional":(226,"d580fd5a7e311fa04db56d31f36906ea07f5f86f")}
KEY=("feita_em","id_veiculo","stop_id")
ROOT=Path(__file__).resolve().parents[1]
def timestamp(s):
    d=datetime.fromisoformat(s.replace("Z","+00:00"))
    assert d.tzinfo is not None, "timezone required"
    return d
for case,(expected,sha) in FILES.items():
    url=f"https://raw.githubusercontent.com/jucmaluco/builders-day-rio/{REF}/mobilidade/caso-{case}/pedidos-de-previsao.csv"
    with urllib.request.urlopen(url,timeout=45) as response:
        data=response.read(4_000_001)
    assert len(data)<=4_000_000
    assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==sha, "source hash mismatch"
    req=csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
    keys=[tuple(row[k] for k in KEY) for row in req]
    assert len(keys)==len(set(keys))==expected
    with (ROOT/f"previsoes-caso-{case}.csv").open(newline="",encoding="utf-8-sig") as f:
        pred=csv.DictReader(f)
        assert pred.fieldnames==[*KEY,"chegada_prevista"]
        seen=set()
        for row in pred:
            assert None not in row
            key=tuple(row[k] for k in KEY)
            assert key not in seen,"duplicate key"
            seen.add(key)
            assert timestamp(row["chegada_prevista"])>=timestamp(row["feita_em"]),"prediction before request"
    assert seen==set(keys),f"{case} missing/extra requests"
    print(f"{case}: {expected} valid unique request keys, no blank predictions")
