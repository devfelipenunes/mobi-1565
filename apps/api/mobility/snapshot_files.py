"""Content-addressed historical assets; optional external storage, strict integrity."""
import base64
import gzip
import hashlib
import io
import os
from pathlib import Path
import re

def verified_raw(packed,sha,size,max_raw,max_packed,compressed_sha=None,*,directory=None):
    if not re.fullmatch(r"[0-9a-f]{64}",sha) or not 0<size<=max_raw:
        raise ValueError("snapshot bounds")
    root=directory if directory is not None else os.getenv("MOBILITY_SNAPSHOT_DIR")
    if root:
        # Only a trusted configuration can set the directory. No request-supplied paths.
        with (Path(root)/ (sha+".json")).open("rb") as f:
            raw=f.read(size+1)
    else:
        if len(packed)>max_packed: raise ValueError("compressed bounds")
        blob=base64.b64decode(packed,validate=True)
        if compressed_sha and hashlib.sha256(blob).hexdigest()!=compressed_sha:
            raise ValueError("compressed integrity")
        with gzip.GzipFile(fileobj=io.BytesIO(blob)) as f:
            raw=f.read(size+1)
    if len(raw)!=size or hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError("snapshot integrity")
    return raw
