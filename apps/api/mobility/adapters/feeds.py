"""Normalize public ITS and GBFS observations; no identity inference."""
from datetime import datetime, timezone
from typing import Callable, Protocol
from urllib.parse import urlencode
from ..domain import GeoPoint, Mode, Provenance, SourceRef, StationAvailability, VehiclePosition, utc
from ..ports import FeedResult, FeedState
from .http import FeedUnavailable, InvalidPayload

class JsonReader(Protocol):
    def read(self, url: str) -> dict: ...

def parse_time(value) -> datetime:
    if type(value) is int:
        return datetime.fromtimestamp(value, tz=timezone.utc)
    if not isinstance(value, str):
        raise ValueError("timestamp required")
    return utc(datetime.fromisoformat(value.replace("Z", "+00:00")))

def source_id(value) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("nonempty string ID required")
    return value

def rows_of(value):
    if not isinstance(value, list) or any(not isinstance(r, dict) for r in value):
        raise ValueError("records must be a list of objects")
    return value

class ITSFeed:
    MODES = {Mode.BUS: "onibus", Mode.BRT: "brt", Mode.TRAM: "vlt"}
    URL = "https://its.mobilidade.rio/v1/geolocalizacao/veiculos"

    def __init__(self, reader: JsonReader, mode: Mode, clock: Callable[[], datetime], limit: int = 5):
        if mode not in self.MODES or not 1 <= limit <= 100:
            raise ValueError("unsupported mode or limit")
        self.reader, self.mode, self.clock, self.limit = reader, mode, clock, limit

    def read(self, cursor: str | None = None) -> FeedResult[VehiclePosition]:
        params = {"modo": self.MODES[self.mode], "limit": self.limit}
        if cursor is not None:
            params["cursor"] = cursor
        try:
            payload = self.reader.read(self.URL + "?" + urlencode(params))
            received = utc(self.clock())
            if not isinstance(payload["providers_status"], dict):
                raise ValueError("provider status missing")
            rows = rows_of(payload["data"])
            next_cursor = payload.get("next_cursor")
            if next_cursor is not None and not isinstance(next_cursor, str):
                raise ValueError("invalid cursor")
            records = tuple(VehiclePosition(
                vehicle=SourceRef("its:" + self.MODES[self.mode], source_id(row["id_veiculo"])),
                mode=self.mode,
                point=GeoPoint(float(row["latitude"]), float(row["longitude"])),
                provenance=Provenance("its", parse_time(row["datetime"]), received),
            ) for row in rows)
            return FeedResult(FeedState.DATA if records else FeedState.EMPTY, records, next_cursor)
        except FeedUnavailable:
            return FeedResult(FeedState.UNAVAILABLE)
        except (InvalidPayload, ValueError, TypeError, KeyError, OverflowError, OSError):
            return FeedResult(FeedState.INVALID)

class GBFSFeed:
    URL = "https://riodejaneiro.publicbikesystem.net/customer/gbfs/v3.0/station_status"

    def __init__(self, reader: JsonReader, clock: Callable[[], datetime]):
        self.reader, self.clock = reader, clock

    def read(self, cursor: str | None = None) -> FeedResult[StationAvailability]:
        if cursor is not None:
            raise ValueError("GBFS is not paginated")
        try:
            payload = self.reader.read(self.URL)
            received = utc(self.clock())
            rows = rows_of(payload["data"]["stations"])
            records = tuple(StationAvailability(
                station=SourceRef("gbfs:bike_rio", source_id(row["station_id"])),
                bikes=row.get("num_vehicles_available"),
                docks=row.get("num_docks_available"),
                provenance=Provenance("gbfs", parse_time(row["last_reported"]) if row.get("last_reported") is not None else None, received),
            ) for row in rows)
            return FeedResult(FeedState.DATA if records else FeedState.EMPTY, records)
        except FeedUnavailable:
            return FeedResult(FeedState.UNAVAILABLE)
        except (InvalidPayload, ValueError, TypeError, KeyError, OverflowError, OSError):
            return FeedResult(FeedState.INVALID)
