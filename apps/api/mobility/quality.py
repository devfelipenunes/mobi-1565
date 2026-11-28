from datetime import datetime
from enum import StrEnum
from math import isfinite
from .domain import Provenance
from .temporal import age_seconds

class Freshness(StrEnum):
    UNKNOWN = "unknown"
    FUTURE = "future"
    FRESH = "fresh"
    STALE = "stale"

def freshness(provenance: Provenance, as_of: datetime, max_age_s: float) -> Freshness:
    if not isfinite(max_age_s) or max_age_s < 0:
        raise ValueError("invalid threshold")
    if provenance.observed_at is None:
        return Freshness.UNKNOWN
    age = age_seconds(provenance.observed_at, as_of)
    if age < 0:
        return Freshness.FUTURE
    return Freshness.FRESH if age <= max_age_s else Freshness.STALE
