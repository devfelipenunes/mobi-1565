"""Full-window municipal replay; original public historic data, no hidden case labels."""
import argparse,csv,gzip,io,json,lzma,resource,time
from collections import defaultdict
from pathlib import Path
from research.data_cycles import GPS,ARR,fetch,ts,quant
from research.projected_replay import load_shapes,replay
from research.replay_data_cycles import evaluate
def batches(body,expected=90):
    total=0;n=0;last=None
    with lzma.LZMAFile(io.BytesIO(body)) as f:
        while True:
            raw=f.readline(32*1024*1024+1)
            if not raw:break
            total+=len(raw);n+=1
            if len(raw)>32*1024*1024 or total>1024*1024*1024:raise ValueError("decompression cap")
            obj=json.loads(raw);stamp=ts(obj["minuto_utc"])
            if stamp is None or (last is not None and stamp-last!=60):raise ValueError("minute sequence")
            last=stamp;yield obj
    if n!=expected:raise ValueError("unexpected window")
def run(day):
    start=time.monotonic();shapes=load_shapes(None);index_s=time.monotonic()-start
    body=fetch("historico/gps-2026-11-"+day+".jsonl.xz",GPS[day])
    with gzip.GzipFile(fileobj=io.BytesIO(fetch("historico/chegadas-observadas-2026-11-"+day+".csv.gz",ARR[day]))) as f:raw=f.read(64*1024*1024+1)
    if len(raw)>64*1024*1024:raise ValueError("arrivals cap")
    truth=defaultdict(list);service=defaultdict(set)
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        k=(r["id_veiculo"],r["shape_id"],r["stop_id"]);truth[k].append(ts(r["chegada_observada"]));service[r["servico"]].add(k)
    cases={}
    for name,watermark,drop in [("w0",0,False),("w30",30,False),("drop20_w30",30,True)]:
        start=time.monotonic()
        events,quality=replay(batches(body),shapes,watermark,drop)
        duration=time.monotonic()-start
        result=evaluate(events,truth)
        result["processing_s"]=round(duration,2)
        result["quality"]=dict(quality)
        # Per-service reference recovery only. Some keys can belong to multiple services, so
        # do not aggregate these strata or interpret unmatched events as false positives.
        rates=[]
        for keys in service.values():
            t={k:truth[k] for k in keys}
            if sum(map(len,t.values()))<100:continue
            ev={k:events[k] for k in keys if k in events}
            rates.append(evaluate(ev,t)["reference_recall"])
        result["service_reference_recall_min100"]=quant(rates)
        cases[name]=result
    return {"day":day,"shapes_indexed":len(shapes),"index_build_s":round(index_s,2),"max_rss_mib":round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1),"cases":cases,"caveat":"Three separate 90-minute windows, not whole days. Reference passages derived from same GPS and similar geometry. No independent field truth, no estimate of all fleet or actual alert latency. RSS includes archive/index/observations."}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("day",choices=list(GPS));r=run(p.parse_args().day);Path("network-replay.json").write_text(json.dumps(r,indent=2));print("NETWORK_REPLAY:"+json.dumps(r,separators=(",",":")))
