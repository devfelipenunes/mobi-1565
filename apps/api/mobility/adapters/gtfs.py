"""Bounded GTFS ingestion. Preserve source IDs and service-day time."""
import csv
import io
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from ..domain import GeoPoint, Mode, Provenance, SourceRef, VehiclePosition, utc

MAX_UNCOMPRESSED = 128 * 1024 * 1024
TABLES = {"stops.txt", "routes.txt", "trips.txt", "stop_times.txt", "calendar.txt", "calendar_dates.txt", "frequencies.txt", "shapes.txt"}

@dataclass(frozen=True, slots=True)
class Stop:
    ref: SourceRef
    name: str
    point: GeoPoint | None

def service_seconds(value: str) -> int:
    parts = value.split(":")
    if len(parts) != 3 or any(not p.isascii() or not p.isdigit() for p in parts):
        raise ValueError("invalid service time")
    h, m, s = map(int, parts)
    if m >= 60 or s >= 60:
        raise ValueError("invalid service time")
    return h * 3600 + m * 60 + s

class Schedule:
    def __init__(self, body: bytes, namespace: str, max_uncompressed: int = MAX_UNCOMPRESSED):
        if len(body) > 32 * 1024 * 1024 or max_uncompressed <= 0 or not namespace:
            raise ValueError("invalid archive limits or namespace")
        self.body, self.namespace, self.limit = body, namespace, max_uncompressed
        with zipfile.ZipFile(io.BytesIO(body)) as z:
            self._validate(z)
    def _validate(self, z):
        entries = z.infolist()
        names = [e.filename for e in entries]
        if len(entries) > 128 or len(names) != len(set(names)):
            raise ValueError("too many or duplicate archive entries")
        if any(e.flag_bits & 1 for e in entries) or sum(e.file_size for e in entries) > self.limit:
            raise ValueError("encrypted or oversized archive")
        if not {"stops.txt", "routes.txt", "trips.txt", "stop_times.txt"} <= set(names):
            raise ValueError("missing required tables")
    def rows(self, name: str):
        if name not in TABLES:
            raise ValueError("unsupported GTFS table")
        with zipfile.ZipFile(io.BytesIO(self.body)) as z:
            if name not in z.namelist():
                return
            with z.open(name) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as stream:
                reader = csv.DictReader(stream)
                if not reader.fieldnames or len(reader.fieldnames) != len(set(reader.fieldnames)):
                    raise ValueError("invalid GTFS header")
                for row in reader:
                    if None in row or any(v is None for v in row.values()):
                        raise ValueError("malformed GTFS row")
                    yield row
    def stops(self):
        for row in self.rows("stops.txt"):
            lat, lon = row.get("stop_lat"), row.get("stop_lon")
            if bool(lat) != bool(lon):
                raise ValueError("partial stop position")
            point = GeoPoint(float(lat), float(lon)) if lat and lon else None
            yield Stop(SourceRef(self.namespace, row["stop_id"]), row.get("stop_name", ""), point)

def vehicle_positions(body: bytes, mode: Mode, namespace: str, received_at: datetime):
    from google.transit import gtfs_realtime_pb2
    if len(body) > 16 * 1024 * 1024:
        raise ValueError("oversized realtime feed")
    feed = gtfs_realtime_pb2.FeedMessage()
    feed.ParseFromString(body)
    if not feed.IsInitialized() or not feed.header.gtfs_realtime_version:
        raise ValueError("invalid realtime feed")
    if feed.header.incrementality == gtfs_realtime_pb2.FeedHeader.DIFFERENTIAL:
        raise ValueError("differential feed needs state")
    received_at = utc(received_at)
    records, skipped = [], 0
    for entity in feed.entity:
        if not entity.HasField("vehicle"):
            continue
        v = entity.vehicle
        if entity.is_deleted or not v.HasField("position") or not v.HasField("vehicle") or not v.vehicle.id:
            skipped += 1
            continue
        try:
            observed = datetime.fromtimestamp(v.timestamp, timezone.utc) if v.HasField("timestamp") else None
            route = SourceRef(namespace, v.trip.route_id) if v.HasField("trip") and v.trip.route_id else None
            records.append(VehiclePosition(SourceRef(namespace, v.vehicle.id), mode, GeoPoint(v.position.latitude, v.position.longitude), Provenance(namespace, observed, received_at), route))
        except (ValueError, OverflowError, OSError):
            skipped += 1
    return tuple(records), skipped
