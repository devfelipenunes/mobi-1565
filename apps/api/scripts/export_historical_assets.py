"""Export existing verified immutable assets without touching their source modules."""
import argparse
import json
import os
from pathlib import Path
from mobility import investigation_snapshot,cco_geometry_snapshot,cco_network_asset,cco_positions_asset
from mobility.snapshot_files import verified_raw

def export(root):
    root=Path(root)
    root.mkdir(parents=True,exist_ok=True)
    manifest={}
    for module,max_raw,max_packed in ((investigation_snapshot,4*1024*1024,700000),(cco_geometry_snapshot,512*1024,200000),
           (cco_network_asset,8*1024*1024,800000),(cco_positions_asset,8*1024*1024,800000)):
        sha=module.RAW_SHA256
        raw=verified_raw(module.PACKED,sha,module.RAW_BYTES,max_raw,max_packed,getattr(module,"GZIP_SHA256",None),directory="")
        path=root/(sha+".json")
        if path.exists():
            verified_raw("",sha,module.RAW_BYTES,max_raw,max_packed,directory=root)
        else:
            # Single trusted publisher; atomic publication of complete files.
            tmp=root/(sha+".tmp")
            with tmp.open("xb") as f:
                f.write(raw)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp,path)
        manifest[module.__name__.split(".")[-1]]={"sha256":sha,"bytes":len(raw),"filename":path.name}
    return manifest

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--directory",required=True)
    a=p.parse_args()
    print(json.dumps(export(a.directory),indent=2))
