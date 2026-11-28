"""Bounded historic-only event examples from verified challenge files."""
import csv,gzip,io,json,hashlib,base64
from pathlib import Path
from scripts.live_adapters import binary
from mobility.interval_candidates import detect
HASHES={"07":"690e54aa6962d8a6415d9b4525ef434cef8d9719597d02fdddd59a0f074c9391","14":"31fca1b73d5340d2e816daed2c48da058195e5ee55bc49687d20ce877d82a9f0","21":"290d8ed8e3bbbbfc110246908de3c0e6c44f76b6e788f60a9bcb37f42fea00b0"}
def run():
    events=[]
    for day,digest in HASHES.items():
        url="https://raw.githubusercontent.com/jucmaluco/builders-day-rio/main/mobilidade/historico/chegadas-observadas-2026-11-"+day+".csv.gz"
        body=binary(url,32*1024*1024)
        if hashlib.sha256(body).hexdigest()!=digest:raise ValueError("source hash")
        with gzip.GzipFile(fileobj=io.BytesIO(body)) as f: raw=f.read(64*1024*1024+1)
        if len(raw)>64*1024*1024:raise ValueError("decompressed size")
        rows=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
        selected=detect(rows,40)
        events.extend(dict(x,source=url,source_sha256=digest) for x in selected)
    out=json.dumps({"kind":"retrospective_candidates","selection":"top deviation from group median; 40 per date, not population counts","items":events},separators=(",",":"),ensure_ascii=False).encode()
    Path("event-candidates.json").write_bytes(out)
    encoded=base64.b64encode(out).decode()
    print("CANDIDATE_COUNT:"+str(len(events)))
    for i in range(0,len(encoded),800):print("CANDIDATES:"+encoded[i:i+800])
if __name__=="__main__":run()
