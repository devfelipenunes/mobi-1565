"""Offline/online SQLite backup to a new private local file; verify before publish."""
import argparse
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

def backup(source,destination):
    dest=Path(destination).resolve()
    source=Path(source).resolve()
    if source==dest or dest.exists() or not source.is_file(): raise ValueError("new destination and existing source required")
    fd,tmp=tempfile.mkstemp(prefix=".backup-",dir=dest.parent)
    os.close(fd)
    try:
        with closing(sqlite3.connect(source.as_uri()+"?mode=ro",uri=True)) as src, closing(sqlite3.connect(tmp)) as out:
            src.backup(out)
            if out.execute("PRAGMA integrity_check").fetchone()[0]!="ok": raise ValueError("backup integrity")
        os.link(tmp,dest) # atomic create, no overwrite
    finally:
        os.unlink(tmp)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--db",required=True)
    p.add_argument("--output",required=True)
    a=p.parse_args()
    backup(a.db,a.output)
