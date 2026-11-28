"""R14b: local SQLite transactional replay, single writer, no external side effects."""
import hashlib,json,sqlite3
from research.incremental_replay import Engine
from research.data_cycles import ts

def encode(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
class InjectedFailure(RuntimeError):pass

class DurableReplay:
    def __init__(self,path,shapes,source,geometry,ttl=1800):
        self.shapes=shapes;self.ttl=ttl
        self.db=sqlite3.connect(path,isolation_level=None,timeout=10)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS state(id INTEGER PRIMARY KEY CHECK(id=1), source TEXT NOT NULL, geometry TEXT NOT NULL, ttl INTEGER NOT NULL, last REAL, checkpoint BLOB NOT NULL, digest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS buckets(stamp REAL PRIMARY KEY, input_digest TEXT NOT NULL, outputs INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS passages(stamp REAL NOT NULL REFERENCES buckets(stamp), ordinal INTEGER NOT NULL, payload BLOB NOT NULL, PRIMARY KEY(stamp,ordinal));
        """)
        raw,sha=Engine(shapes,ttl=ttl).checkpoint()
        self.db.execute("INSERT OR IGNORE INTO state VALUES(1,?,?,?,NULL,?,?)",(source,geometry,ttl,raw,sha))
        if self.db.execute("SELECT source,geometry,ttl FROM state").fetchone()!=(source,geometry,ttl):
            self.close();raise ValueError("source, geometry or config mismatch")
    def close(self):self.db.close()
    def apply(self,obj,fail=None):
        stamp=ts(obj["minuto_utc"])
        if stamp is None or stamp%60:raise ValueError("invalid minute")
        digest=hashlib.sha256(encode(obj)).hexdigest()
        db=self.db;db.execute("BEGIN IMMEDIATE")
        try:
            old=db.execute("SELECT input_digest,outputs FROM buckets WHERE stamp=?",(stamp,)).fetchone()
            if old:
                if old[0]!=digest:raise ValueError("conflicting retry")
                db.execute("COMMIT");return {"duplicate":True,"outputs":old[1]}
            last,raw,sha=db.execute("SELECT last,checkpoint,digest FROM state").fetchone()
            if last is not None and stamp!=last+60:raise ValueError("nonconsecutive bucket")
            engine=Engine.restore(self.shapes,raw,sha)
            if engine.end!=(last+60 if last is not None else None):raise ValueError("offset mismatch")
            outputs=engine.step(obj)
            if fail=="after_compute":raise InjectedFailure(fail)
            db.execute("INSERT INTO buckets VALUES(?,?,?)",(stamp,digest,len(outputs)))
            db.executemany("INSERT INTO passages VALUES(?,?,?)",((stamp,i,encode(row)) for i,row in enumerate(outputs)))
            if fail=="after_output":raise InjectedFailure(fail)
            raw,sha=engine.checkpoint()
            db.execute("UPDATE state SET last=?,checkpoint=?,digest=? WHERE id=1",(stamp,raw,sha))
            if fail=="before_commit":raise InjectedFailure(fail)
            db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:db.execute("ROLLBACK")
            raise
        if fail=="after_commit":raise InjectedFailure(fail)
        return {"duplicate":False,"outputs":len(outputs)}
    def rows(self):
        for (raw,) in self.db.execute("SELECT payload FROM passages ORDER BY stamp,ordinal"):
            yield tuple(json.loads(raw))
    def counts(self):
        return self.db.execute("SELECT count(*),coalesce(sum(outputs),0) FROM buckets").fetchone()
