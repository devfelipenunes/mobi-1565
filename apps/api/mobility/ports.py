from dataclasses import dataclass
from enum import StrEnum
from typing import Generic, Protocol, TypeVar
from .domain import VehiclePosition, StationAvailability

T = TypeVar("T")
class FeedState(StrEnum):
    DATA = "data"
    EMPTY = "empty"
    UNAVAILABLE = "unavailable"
    INVALID = "invalid"

@dataclass(frozen=True, slots=True)
class FeedResult(Generic[T]):
    state: FeedState
    records: tuple[T, ...] = ()
    next_cursor: str | None = None
    def __post_init__(self):
        if (self.state == FeedState.DATA) != bool(self.records):
            raise ValueError("DATA requires records; other states must not contain records")

class VehicleFeed(Protocol):
    def read(self, cursor: str | None = None) -> FeedResult[VehiclePosition]: ...

class BicycleFeed(Protocol):
    def read(self, cursor: str | None = None) -> FeedResult[StationAvailability]: ...
