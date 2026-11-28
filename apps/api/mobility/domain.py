from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
from math import isfinite

class Mode(StrEnum):
    BUS = "bus"
    BRT = "brt"
    TRAM = "tram"
    METRO = "metro"
    RAIL = "rail"
    FERRY = "ferry"
    BICYCLE = "bicycle"
    WALK = "walk"

def utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timezone required")
    return value.astimezone(timezone.utc)

@dataclass(frozen=True, slots=True)
class SourceRef:
    namespace: str
    identifier: str
    def __post_init__(self):
        if not self.namespace.strip() or not self.identifier.strip():
            raise ValueError("source namespace and identifier required")

@dataclass(frozen=True, slots=True)
class GeoPoint:
    latitude: float
    longitude: float
    def __post_init__(self):
        if not isfinite(self.latitude) or not -90 <= self.latitude <= 90:
            raise ValueError("invalid latitude")
        if not isfinite(self.longitude) or not -180 <= self.longitude <= 180:
            raise ValueError("invalid longitude")
    def geojson(self) -> dict:
        return {"type": "Point", "coordinates": [self.longitude, self.latitude]}

@dataclass(frozen=True, slots=True)
class Provenance:
    source: str
    observed_at: datetime | None
    received_at: datetime
    def __post_init__(self):
        if not self.source.strip():
            raise ValueError("source required")
        object.__setattr__(self, "received_at", utc(self.received_at))
        if self.observed_at is not None:
            object.__setattr__(self, "observed_at", utc(self.observed_at))

@dataclass(frozen=True, slots=True)
class VehiclePosition:
    vehicle: SourceRef
    mode: Mode
    point: GeoPoint
    provenance: Provenance
    route: SourceRef | None = None

@dataclass(frozen=True, slots=True)
class StationAvailability:
    station: SourceRef
    bikes: int | None
    docks: int | None
    provenance: Provenance
    def __post_init__(self):
        for count in (self.bikes, self.docks):
            if count is not None and (type(count) is not int or count < 0):
                raise ValueError("invalid availability count")
