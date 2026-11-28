"""Local analytical snapshot repository. No writes from serverless requests."""
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable
from .domain import utc

@dataclass(frozen=True, slots=True)
class Snapshot:
    source: str
    captured_at: datetime
    state: str
    payload: str
    def __post_init__(self):
        if not self.source.strip() or self.state not in {"data","empty","invalid","unavailable"}:
            raise ValueError("invalid snapshot metadata")
        object.__setattr__(self,"captured_at",utc(self.captured_at))
        if len(self.payload.encode("utf-8")) > 8*1024*1024:
            raise ValueError("payload too large")
        import json
        value = json.loads(self.payload)
        if not isinstance(value,(dict,list)):
            raise ValueError("payload must be an object or list")

class LocalSnapshots:
    """DuckDB file for trusted local ingestion. Explicit time cutoffs on reads."""
    def __init__(self,path: str | Path):
        import duckdb
        self.connection=duckdb.connect(str(path))
        self.connection.execute("SET TimeZone='UTC'")
        self.connection.execute("""CREATE TABLE IF NOT EXISTS snapshots (
            source VARCHAR NOT NULL, captured_at TIMESTAMPTZ NOT NULL,
            state VARCHAR NOT NULL, payload JSON NOT NULL,
            PRIMARY KEY(source,captured_at))""")
    def close(self):
        self.connection.close()
    def __enter__(self):
        return self
    def __exit__(self,*_):
        self.close()
    def append(self,rows: Iterable[Snapshot]):
        self.connection.execute("BEGIN")
        try:
            for row in rows:
                self.connection.execute("INSERT INTO snapshots VALUES (?,?,?,?) ON CONFLICT DO NOTHING",
                    [row.source,row.captured_at,row.state,row.payload])
            self.connection.execute("COMMIT")
        except Exception:
            self.connection.execute("ROLLBACK")
            raise
    def history(self,source: str,cutoff: datetime,limit: int=100):
        if not 1 <= limit <= 1000:
            raise ValueError("invalid limit")
        rows=self.connection.execute("SELECT source,captured_at,state,CAST(payload AS VARCHAR) FROM snapshots WHERE source=? AND captured_at<=? ORDER BY captured_at DESC LIMIT ?",
            [source,utc(cutoff),limit]).fetchall()
        return tuple(Snapshot(*row) for row in rows)
    def export_parquet(self,path: Path):
        # Only trusted local callers may choose the destination.
        target=Path(path)
        if target.suffix.lower()!=".parquet" or target.exists():
            raise ValueError("new parquet path required")
        self.connection.execute("COPY (SELECT * FROM snapshots ORDER BY source,captured_at) TO ? (FORMAT PARQUET)",[str(target)])
