"""D18: prefix invariance, no final flush in operational replay."""
import json,gzip,io
from pathlib import Path
from research.data_cycles import fetch,ts
from research.replay_data_cycles import EXAMPLES
from research.projected_replay import load_shapes,replay
def run():
    out={}
    for line,(gh,_) in EXAMPLES.items():
        with gzip.GzipFile(fileobj=io.BytesIO(fetch("exemplos/linha-"+line+"/gps.jsonl.gz",gh))) as f:raw=f.read(64*1024*1024+1)
        if len(raw)>64*1024*1024:raise ValueError("cap")
        minutes=[json.loads(x) for x in raw.splitlines() if x];shapes=load_shapes(line)
        full,_=replay(minutes,shapes,30,flush=False)
        cuts=[]
        for i in (15,30,60,89):
            if i>len(minutes):continue
            partial,_=replay(minutes[:i],shapes,30,flush=False)
            cutoff=ts(minutes[i-1]["minuto_utc"])+60
            prefix={k:[v for v in rs if v[1]<=cutoff] for k,rs in full.items()}
            prefix={k:v for k,v in prefix.items() if v}
            assert prefix==dict(partial),(line,i)
            assert all(t<=available<=cutoff for rs in partial.values() for t,available in rs)
            cuts.append({"minutes":i,"passages":sum(map(len,partial.values()))})
        out[line]=cuts
    return {"lines":out,"prefix_checks":sum(map(len,out.values())),"caveat":"Prefix comparison against same algorithm; no future receipt buckets or end-of-window flush. Does not verify independent real-world arrival accuracy."}
if __name__=="__main__":
    r=run();Path("causal.json").write_text(json.dumps(r,indent=2));print("CAUSAL:"+json.dumps(r,separators=(",",":")))
