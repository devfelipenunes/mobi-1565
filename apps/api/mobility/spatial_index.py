"""Small-set spatial operations; no external map or routing service."""
from typing import Iterable
from math import isfinite
from .domain import GeoPoint, SourceRef
from .geospatial import distance_m

def within_radius(origin: GeoPoint, candidates: Iterable[tuple[SourceRef, GeoPoint]], radius_m: float) -> tuple[tuple[SourceRef, float], ...]:
    if not isfinite(radius_m) or radius_m < 0:
        raise ValueError("invalid radius")
    matches = []
    for ref, point in candidates:
        distance = distance_m(origin, point)
        if distance <= radius_m:
            matches.append((ref, distance))
    return tuple(sorted(matches, key=lambda pair: (pair[1], pair[0].namespace, pair[0].identifier)))
