"""Stable source identifiers; capabilities are observed, not service guarantees."""
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class Source:
    id: str
    mode: str
    format: str
    capability: str
    live: bool

SOURCES = (
    Source("its.bus","bus","json","vehicle_positions",True),
    Source("its.brt","brt","json","vehicle_positions",True),
    Source("its.vlt","tram","json","vehicle_positions",True),
    Source("gtfs.bus","bus","protobuf","vehicle_positions",True),
    Source("gtfs.brt","brt","protobuf","vehicle_positions",True),
    Source("gtfs.schedule","multimodal","zip","schedule",False),
    Source("gbfs","bicycle","json","station_availability",True),
    Source("arcgis.metro","metro","json","station_points",False),
)
def source_by_id(identifier: str) -> Source:
    for source in SOURCES:
        if source.id == identifier:
            return source
    raise KeyError(identifier)
