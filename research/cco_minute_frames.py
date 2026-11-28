"""Materialize independently verifiable minute frames, without publishing vehicle identities."""
import base64,gzip,hashlib,json,sys
from pathlib import Path
from research.data_cycles import GPS,fetch,ts
from research.network_replay_cycles import batches

def materialize(body,segment):
    if not 0<=segment<5:raise ValueError("segment")
    frames=[]
    for i,obj in enumerate(batches(body)):
        if not segment*18<=i<(segment+1)*18:continue
        end=ts(obj["minuto_utc"])+60
        seen={}
        for r in obj["registros"]:
            t=ts(r.get("datetime"));vid=r.get("id_veiculo")
            if not vid or t is None or not end-120<=t<end:continue
            try:lon,lat=float(r["longitude"]),float(r["latitude"])
            except (TypeError,ValueError,KeyError):continue
            if not(-180<=lon<=180 and -90<=lat<=90):continue
            key=(str(r.get("modo") or ""),str(r.get("fornecedor") or ""),str(vid))
            if key not in seen or t>seen[key][0]:seen[key]=(t,lon,lat,str(r.get("servico") or ""))
        # Frame-local indices only. Match the existing five-minute materializer exactly.
        pts=[[round(v[1],5),round(v[2],5),v[3],k[0]] for k,v in sorted(seen.items())]
        frames.append({"bucket":i,"available_at_epoch":int(end),"points":pts})
    if len(frames)!=18:raise ValueError("segment frames")
    d={"schema_version":1,"historical_only":True,"day":"2026-11-21","gps_sha256":GPS["21"],"segment":segment,"frames":frames}
    raw=json.dumps(d,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
    packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
    if len(raw)>8*1024*1024 or len(packed)>800000:raise ValueError("segment size cap")
    return raw,packed

if __name__=="__main__":
    segment=int(sys.argv[1]);raw,packed=materialize(fetch("historico/gps-2026-11-21.jsonl.xz",GPS["21"]),segment)
    sha=hashlib.sha256(raw).hexdigest()
    Path(f"cco_minute_asset_{segment}.py").write_text(f'RAW_SHA256="{sha}"\nRAW_BYTES={len(raw)}\nPACKED=(\n'+''.join(f'"{packed[i:i+1000]}"\n' for i in range(0,len(packed),1000))+')\n')
    print("MINUTE_META:"+json.dumps({"segment":segment,"sha":sha,"raw_bytes":len(raw),"packed_chars":len(packed),"counts":[len(f["points"]) for f in json.loads(raw)["frames"]]}))
    for i in range(0,len(packed),2000):print(f"MINUTE_PACK:{i}:{packed[i:i+2000]}")
