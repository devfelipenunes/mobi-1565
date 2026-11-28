"""Describe sample quality, not city-wide coverage or operational truth."""
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from .domain import VehiclePosition, StationAvailability, utc
from .quality import freshness

@dataclass(frozen=True)
class SampleQuality:
    total: int
    distinct_entities: int
    duplicate_observations: int
    timestamp_states: dict[str,int]
    unknown_availability_fields: int

def summarize(records, as_of: datetime, max_age_s: float) -> SampleQuality:
    as_of = utc(as_of)
    states, seen, ids = Counter(), set(), set()
    total = duplicates = unknown = 0
    for record in records:
        total += 1
        p = record.provenance
        states[freshness(p, as_of, max_age_s).value] += 1
        if isinstance(record, VehiclePosition):
            ident, value = record.vehicle, record.point
        elif isinstance(record, StationAvailability):
            ident, value = record.station, (record.bikes,record.docks)
            unknown += int(record.bikes is None)+int(record.docks is None)
        else:
            raise TypeError("unsupported observation")
        ids.add(ident)
        key = (ident, p.source, p.observed_at, value)
        if p.observed_at is not None:
            if key in seen: duplicates += 1
            seen.add(key)
    return SampleQuality(total,len(ids),duplicates,dict(states),unknown)
