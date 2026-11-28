"""Bounded ITS minute collection. Separate worker, never a serverless request."""
import hashlib
import hmac
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from .adapters.feeds import ITSFeed, parse_time
from .adapters.http import FeedUnavailable, InvalidPayload
from .domain import GeoPoint, utc

MODES = {"bus": "onibus", "brt": "brt", "tram": "vlt"}
SCHEMA = """
CREATE TABLE IF NOT EXISTS attempts (
  mode TEXT NOT NULL, minute TEXT NOT NULL, collected TEXT NOT NULL,
  state TEXT NOT NULL, pages INTEGER NOT NULL, received INTEGER NOT NULL,
  rejected INTEGER NOT NULL, providers TEXT NOT NULL,
  PRIMARY KEY(mode,minute,collected));
CREATE TABLE IF NOT EXISTS observations (
  mode TEXT NOT NULL, minute TEXT NOT NULL, fingerprint TEXT NOT NULL,
  observed TEXT NOT NULL, payload TEXT NOT NULL,
  first_collected TEXT,
  PRIMARY KEY(mode,fingerprint));
CREATE INDEX IF NOT EXISTS obs_minute ON observations(mode,minute);
CREATE INDEX IF NOT EXISTS attempt_minute ON attempts(mode,minute,collected);
CREATE TABLE IF NOT EXISTS gtfs_latest_frame (id INTEGER PRIMARY KEY CHECK(id=1), collected TEXT NOT NULL, payload TEXT NOT NULL);
"""

def stamp(t):
    return utc(t).isoformat()

def minute_of(t):
    return utc(t).replace(second=0, microsecond=0)

def collect_minute(reader, mode, minute, key, clock, *, page_size=500, max_pages=20):
    if mode not in MODES or len(key)<32 or not 1<=page_size<=500 or not 1<=max_pages<=30:
        raise ValueError("invalid collection limits")
    minute=minute_of(minute)
    if minute>=minute_of(clock()):
        raise ValueError("only closed minutes")
    cursor=None
    seen=set()
    rows={}
    providers={}
    received=rejected=pages=0
    state="incomplete"
    try:
        for _ in range(max_pages):
            q={"modo":MODES[mode],"minuto_utc":stamp(minute),"limit":page_size}
            if cursor is not None: q["cursor"]=cursor
            body=reader.read(ITSFeed.URL+"?"+urlencode(q))
            pages+=1
            if minute_of(parse_time(body["minuto_utc"]))!=minute:
                raise ValueError("wrong minute")
            statuses=body["providers_status"]
            if not isinstance(statuses,dict) or not all(isinstance(k,str) and isinstance(v,str) for k,v in statuses.items()):
                raise ValueError("invalid provider status")
            for k,v in statuses.items():
                if k in providers and providers[k]!=v: providers[k]="changed"
                else: providers[k]=v
            page=body["data"]
            if not isinstance(page,list) or len(page)>page_size: raise ValueError("invalid page")
            received+=len(page)
            for row in page:
                try:
                    if not isinstance(row,dict) or row.get("modo")!=MODES[mode]: raise ValueError()
                    provider,vehicle=row["fornecedor"],row["id_veiculo"]
                    if not all(isinstance(x,str) and 0<len(x)<=256 for x in (provider,vehicle)): raise ValueError()
                    point=GeoPoint(float(row["latitude"]),float(row["longitude"]))
                    observed=stamp(parse_time(row["datetime"]))
                    receipt=row.get("datetime_servidor")
                    receipt=stamp(parse_time(receipt)) if receipt is not None else None
                    def optional_text(name):
                        v=row.get(name)
                        if v is not None and (not isinstance(v,str) or len(v)>256): raise ValueError()
                        return v
                    direction=row.get("direction_id")
                    if direction is not None and (type(direction) is not int or direction not in (0,1)): raise ValueError()
                    token=hmac.new(key,json.dumps([provider,mode,vehicle],separators=(",",":")).encode(),hashlib.sha256).hexdigest()
                    payload={"vehicle_token":token,"provider":provider,"observed_at":observed,"provider_received_at":receipt,
                             "latitude":point.latitude,"longitude":point.longitude,"line":optional_text("servico"),
                             "route_id":optional_text("route_id"),"shape_id":optional_text("shape_id"),"direction_id":direction}
                    encoded=json.dumps(payload,sort_keys=True,separators=(",",":"),allow_nan=False)
                    fingerprint=hashlib.sha256(encoded.encode()).hexdigest()
                    rows[fingerprint]=(observed,encoded)
                except (KeyError,TypeError,ValueError,OverflowError):
                    rejected+=1
            cursor=body["next_cursor"]
            if cursor is None:
                # Provider statuses are preserved; no assertion of fleet coverage.
                state="pending" if any(v.lower() in ("pending","changed") for v in providers.values()) else "observed"
                break
            if not isinstance(cursor,str) or not 0<len(cursor)<=48 or cursor in seen:
                raise ValueError("invalid cursor")
            seen.add(cursor)
    except FeedUnavailable as exc:
        state="rate_limited" if str(exc)=="HTTP 429" else "unavailable"
    except (InvalidPayload,KeyError,TypeError,ValueError,OverflowError):
        state="invalid"
    return {"mode":mode,"minute":stamp(minute),"collected":stamp(clock()),"state":state,
            "pages":pages,"received":received,"rejected":rejected,"providers":providers,"rows":rows}

def open_store(path):
    db=sqlite3.connect(path,timeout=10)
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript(SCHEMA)
    if "first_collected" not in {r[1] for r in db.execute("PRAGMA table_info(observations)")}:
        # Legacy observations have unknown receipt time; do not fabricate it.
        db.execute("ALTER TABLE observations ADD COLUMN first_collected TEXT")
    db.execute("CREATE INDEX IF NOT EXISTS obs_receipt ON observations(mode,first_collected)")
    db.commit()
    return db

def persist(db, result):
    with db:
        db.execute("INSERT OR IGNORE INTO attempts VALUES (?,?,?,?,?,?,?,?)",
          (result["mode"],result["minute"],result["collected"],result["state"],result["pages"],result["received"],
           result["rejected"],json.dumps(result["providers"],sort_keys=True)))
        if result["state"] in ("observed","pending","incomplete"):
            db.executemany("INSERT OR IGNORE INTO observations(mode,minute,fingerprint,observed,payload,first_collected) VALUES (?,?,?,?,?,?)",
              [(result["mode"],result["minute"],fp,observed,payload,result["collected"]) for fp,(observed,payload) in result["rows"].items()])

        if result.get("latest_gtfs_frame") is not None:
            if result["mode"]!="bus" or result["state"]!="observed" or source_name(db)!="gtfs.bus":raise ValueError("invalid latest frame source")
            db.execute("INSERT INTO gtfs_latest_frame VALUES (1,?,?) ON CONFLICT(id) DO UPDATE SET collected=excluded.collected,payload=excluded.payload WHERE excluded.collected>gtfs_latest_frame.collected",(result["collected"],result["latest_gtfs_frame"]))

def status(db, now):
    output=[]
    for mode in MODES:
        a=db.execute("SELECT minute,collected,state,pages,received,rejected,providers FROM attempts WHERE mode=? ORDER BY collected DESC LIMIT 1",(mode,)).fetchone()
        last=db.execute("SELECT MAX(observed) FROM observations WHERE mode=?",(mode,)).fetchone()[0]
        output.append({"mode":mode,"state":a[2] if a else "not_collected","requested_minute":a[0] if a else None,
            "collected_at":a[1] if a else None,"pages":a[3] if a else 0,"records_received":a[4] if a else 0,
            "records_rejected":a[5] if a else 0,"providers":json.loads(a[6]) if a else {},
            "last_observed_at":last,"age_seconds":max(0,int((utc(now)-parse_time(last)).total_seconds())) if last else None})
    return {"kind":"operational_source_status","coverage_verified":False,"sources":output}

def prune(db, now, days):
    if not 1<=days<=30: raise ValueError("retention must be 1–30 days")
    cutoff=stamp(utc(now)-timedelta(days=days))
    with db:
        db.execute("DELETE FROM observations WHERE minute<?",(cutoff,))
        db.execute("DELETE FROM attempts WHERE collected<?",(cutoff,))
        db.execute("DELETE FROM gtfs_latest_frame WHERE collected<?",(cutoff,))

def bind_source(db,source):
    """Refuse accidental cross-source writes; old nonempty databases are ITS only."""
    if source not in ("its","gtfs.bus"):raise ValueError("unknown source")
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS pilot_source (id INTEGER PRIMARY KEY CHECK(id=1), source TEXT NOT NULL)")
        row=db.execute("SELECT source FROM pilot_source WHERE id=1").fetchone()
        if row is None:
            old=db.execute("SELECT 1 FROM attempts LIMIT 1").fetchone()
            if old and source!="its":raise ValueError("existing database requires ITS source")
            db.execute("INSERT INTO pilot_source VALUES (1,?)",(source,))
        elif row[0]!=source:raise ValueError("database bound to another source")

def source_name(db):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='pilot_source'").fetchone():return "its"
    row=db.execute("SELECT source FROM pilot_source WHERE id=1").fetchone()
    return row[0] if row else "its"

def bind_schedule(db,digest):
    if len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest):raise ValueError("schedule hash")
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS pilot_schedule (id INTEGER PRIMARY KEY CHECK(id=1), digest TEXT NOT NULL)")
        row=db.execute("SELECT digest FROM pilot_schedule WHERE id=1").fetchone()
        if row is None:db.execute("INSERT INTO pilot_schedule VALUES (1,?)",(digest,))
        elif row[0]!=digest:raise ValueError("schedule changed; start a separate pilot")
