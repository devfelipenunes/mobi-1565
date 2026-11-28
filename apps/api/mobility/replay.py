"""Point-in-time, deterministic in-memory replay; not a persistent store."""
from datetime import datetime
from typing import Iterable, Protocol, TypeVar
from .domain import Provenance, utc

class Observation(Protocol):
    @property
    def provenance(self) -> Provenance: ...

T = TypeVar("T", bound=Observation)

def as_of(records: Iterable[T], cutoff: datetime) -> tuple[T, ...]:
    """Exclude observations not yet received, with unknown/future event time.
    Stable sort by event and receipt times, preserving input order for ties.
    """
    cutoff = utc(cutoff)
    eligible = (
        record for record in records
        if record.provenance.observed_at is not None
        and record.provenance.observed_at <= cutoff
        and record.provenance.received_at <= cutoff
    )
    return tuple(sorted(eligible, key=lambda r: (r.provenance.observed_at, r.provenance.received_at)))
