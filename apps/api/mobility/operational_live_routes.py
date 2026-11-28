"""Read-only pilot endpoint; a shared persistent volume is required."""
from contextlib import closing
import os
import sqlite3
from datetime import datetime,timezone
from pathlib import Path
from fastapi import APIRouter,HTTPException
from .operational_ingest import status

router=APIRouter(prefix="/v1/sources")

@router.get("/freshness")
def freshness():
    path=os.environ.get("MOBILITY_OPERATIONAL_DB")
    if not path:
        raise HTTPException(503,"operational store not configured")
    try:
        uri=Path(path).resolve().as_uri()+"?mode=ro"
        with closing(sqlite3.connect(uri,uri=True,timeout=2)) as db:
            return status(db,datetime.now(timezone.utc))
    except (OSError,sqlite3.Error,ValueError):
        raise HTTPException(503,"operational store unavailable")
