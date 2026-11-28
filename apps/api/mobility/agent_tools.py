"""Read-only, provider-neutral deterministic tools. No model, network or mutations."""
from dataclasses import dataclass
from datetime import datetime
from .domain import GeoPoint, SourceRef, utc
from .analytics import nearest, intervals_seconds
from .replay import as_of

@dataclass(frozen=True)
class Evidence:
    source: str
    cutoff: datetime
    sample_count: int
    semantics: str

def proximity_tool(origin:GeoPoint, observations, cutoff:datetime,limit:int=5):
    eligible=as_of(observations,cutoff)
    latest={}
    for row in eligible:
        latest[row.vehicle]=row
    points=((ref,row.point) for ref,row in latest.items())
    matches=nearest(origin,points,limit)
    return {"matches":[{"namespace":ref.namespace,"id":ref.identifier,"distance_m":distance} for ref,distance in matches],
            "evidence":Evidence("provided observations",utc(cutoff),len(eligible),"straight-line distances; not walking time")}

def interval_tool(times,cutoff:datetime):
    cutoff=utc(cutoff)
    accepted=tuple(utc(t) for t in times if utc(t)<=cutoff)
    return {"intervals_s":intervals_seconds(accepted),
            "evidence":Evidence("provided timestamps",cutoff,len(accepted),"event intervals; not service headway unless events represent arrivals")}
