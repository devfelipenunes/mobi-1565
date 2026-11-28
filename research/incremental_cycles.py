"""Compare complete municipal streams, with checkpoint restart, to original batch replay."""
import argparse,hashlib,json,resource,time
from collections import defaultdict,Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from research.data_cycles import GPS,fetch,quant
from research.network_replay_cycles import batches
from research.projected_replay import load_shapes,replay
from research.incremental_replay import Engine

def key(row):return json.dumps(row,separators=(",",":"),ensure_ascii=True)
def digest(rows):
    h=hashlib.sha256()
    for r in sorted(rows):h.update(r.encode()+b"\n")
    return h.hexdigest()
def run(day):
    shapes=load_shapes(None);body=fetch("historico/gps-2026-11-"+day+".jsonl.xz",GPS[day])
    start=time.monotonic();base,_=replay(batches(body),shapes,30,flush=False)
    reference=Counter(key((v,s,p,t,a)) for (v,s,p),rs in base.items() for t,a in rs);del base
    base_s=time.monotonic()-start;cases={}
    for ttl in (600,1800):
        engine=Engine(shapes,ttl=ttl);rows=Counter();times=[];checkpoints=[]
        start=time.monotonic()
        with TemporaryDirectory() as tmp:
            for i,obj in enumerate(batches(body),1):
                t=time.monotonic();out=engine.step(obj);times.append(time.monotonic()-t)
                rows.update(key(x) for x in out)
                if i in (30,60):
                    raw,sha=engine.checkpoint();p=Path(tmp)/"state.json";p.write_bytes(raw)
                    checkpoints.append(len(raw));engine=Engine.restore(shapes,p.read_bytes(),sha);p.unlink();del raw
        added=sum((rows-reference).values());missing=sum((reference-rows).values())
        cases[str(ttl)]={"emitted":sum(rows.values()),"extra_vs_batch":added,"missing_vs_batch":missing,"exact_output_multiset":rows==reference,"processing_including_checkpoint_s":round(time.monotonic()-start,3),"bucket_ms":quant([t*1000 for t in times]),"checkpoint_bytes":checkpoints,"state_peaks":dict(engine.peaks),"state_expired":engine.counts["state_expired"],"digest":digest(rows.elements())}
    # Restart equivalence independent of batch baseline: same TTL uninterrupted.
    engine=Engine(shapes,ttl=1800);rows=Counter()
    for obj in batches(body):rows.update(key(x) for x in engine.step(obj))
    assert digest(rows.elements())==cases["1800"]["digest"],"restart output differs"
    return {"day":day,"batch_outputs":sum(reference.values()),"batch_processing_s":round(base_s,3),"restart_equivalent_ttl1800":True,"cases":cases,"process_peak_rss_mib":round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1),"caveat":"No final flush. Exact output agreement against same-algorithm batch, not field accuracy. RSS includes GTFS, baseline and output counters; not standalone streaming memory. Checkpoints are temporary local files and contain internal IDs; not uploaded. Durable atomic offset/output commit and production restart semantics remain pending."}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("day",choices=list(GPS));r=run(p.parse_args().day);Path("incremental.json").write_text(json.dumps(r,indent=2));print("INCREMENTAL:"+json.dumps(r,separators=(",",":")))
