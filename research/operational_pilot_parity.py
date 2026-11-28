"""Same-algorithm real historical parity for the promoted backend kernel.
Reference arrivals are GPS-derived, not independent field labels.
"""
import csv,gzip,io,json,hashlib
from collections import defaultdict,Counter
from research.data_cycles import fetch,ts
from research.replay_data_cycles import EXAMPLES,evaluate
from research.projected_replay import load_shapes
from research.incremental_replay import Engine as Reference
from mobility.operational_projection import Engine as Pilot

def run(line="867"):
    gh,ah=EXAMPLES[line]
    prefix="exemplos/linha-"+line+"/"
    with gzip.GzipFile(fileobj=io.BytesIO(fetch(prefix+"gps.jsonl.gz",gh))) as f:
        body=f.read(64*1024*1024+1)
    if len(body)>64*1024*1024:raise ValueError("GPS bound")
    shapes=load_shapes(line)
    ref=Reference(shapes);pilot=Pilot(shapes)
    events=defaultdict(list);counts=0;minutes=0
    for raw in body.splitlines():
        if not raw:continue
        obj=json.loads(raw)
        a=ref.step(obj);b=pilot.step(obj)
        assert Counter(a)==Counter(b),"backend kernel diverged"
        minutes+=1;counts+=len(b)
        for v,s,stop,t,available in b:events[v,s,stop].append((t,available))
        if minutes==30:
            raw,digest=pilot.checkpoint()
            pilot=Pilot.restore(shapes,raw,digest)
    truth=defaultdict(list)
    for r in csv.DictReader(io.StringIO(fetch(prefix+"chegadas-observadas.csv",ah).decode("utf-8-sig"))):
        truth[r["id_veiculo"],r["shape_id"],r["stop_id"]].append(ts(r["chegada_observada"]))
    return {"line":line,"minutes":minutes,"passages":counts,"exact_kernel_parity":True,
            "checkpoint_restart_parity":True,"reference":evaluate(events,truth),
            "limits":"Same shape loader and algorithm, no independent ground truth; production normalization/GTFS coverage not established."}
if __name__=="__main__":
    print(json.dumps(run(),indent=2))
