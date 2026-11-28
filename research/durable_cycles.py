"""Full-window transactional replay with simulated failure and retry. Aggregate artifacts only."""
import argparse,json,time,resource
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from research.data_cycles import GPS,GTFS,fetch,quant
from research.network_replay_cycles import batches
from research.projected_replay import load_shapes
from research.incremental_replay import Engine
from research.durable_replay import DurableReplay,InjectedFailure,encode
def run(day):
    shapes=load_shapes(None);body=fetch("historico/gps-2026-11-"+day+".jsonl.xz",GPS[day])
    baseline=Engine(shapes);expected=Counter()
    faults={20:"after_compute",30:"after_output",45:"before_commit",60:"after_commit"};times=[];checks=[]
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/"state.sqlite"
        def open_db():return DurableReplay(path,shapes,GPS[day],GTFS)
        store=open_db();start=time.monotonic()
        for i,obj in enumerate(batches(body),1):
            expected.update(encode(r) for r in baseline.step(obj))
            t=time.monotonic()
            if i in faults:
                try:store.apply(obj,fail=faults[i])
                except InjectedFailure:pass
                else:raise AssertionError("missing injected failure")
                store.close();store=open_db()
                assert store.counts()[0]==(i if faults[i]=="after_commit" else i-1)
                result=store.apply(obj)
                assert result["duplicate"]==(faults[i]=="after_commit")
                checks.append({"minute":i,"phase":faults[i],"recovered":True})
            else:store.apply(obj)
            assert store.apply(obj)["duplicate"]
            times.append((time.monotonic()-t)*1000)
        actual=Counter(encode(r) for r in store.rows())
        counts=store.counts()
        assert actual==expected and counts==(90,sum(expected.values()))
        assert store.db.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
        store.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        size=path.stat().st_size;store.close()
        return {"day":day,"buckets":counts[0],"outputs":counts[1],"exact_multiset":True,"duplicate_retries":90,"faults":checks,"elapsed_s":round(time.monotonic()-start,2),"bucket_ms":quant(times),"db_bytes":size,"peak_rss_mib":round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1),"caveat":"Local SQLite WAL FULL single writer; simulated exceptions and close/reopen, not process kill/power loss/distributed durability. Runtime includes baseline and retries. Raw state not uploaded."}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("day",choices=list(GPS));r=run(p.parse_args().day);Path("durable.json").write_text(json.dumps(r,indent=2));print("DURABLE:"+json.dumps(r,separators=(",",":")))
