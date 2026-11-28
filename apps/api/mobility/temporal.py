from datetime import datetime
from .domain import utc

def age_seconds(observed_at: datetime, as_of: datetime) -> float:
    return (utc(as_of) - utc(observed_at)).total_seconds()

def in_window(value: datetime, start: datetime, end: datetime) -> bool:
    value, start, end = utc(value), utc(start), utc(end)
    if end <= start:
        raise ValueError("window end must follow start")
    return start <= value < end
