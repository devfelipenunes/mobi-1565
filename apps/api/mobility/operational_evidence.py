"""Versioned public research aggregates; not live incidents or contract findings."""
from datetime import date

DAYS = (
    {"date":"2026-11-07","rows":73044,"groups":21480,"eligible_groups":8319,"intervals":39969,"median_min":12.43,"over_20_min":10336,"under_2_min":3772,"p95_min":33.52},
    {"date":"2026-11-14","rows":78438,"groups":23033,"eligible_groups":8884,"intervals":43050,"median_min":13.13,"over_20_min":10862,"under_2_min":3932,"p95_min":31.58},
    {"date":"2026-11-21","rows":71388,"groups":19967,"eligible_groups":8119,"intervals":40092,"median_min":13.13,"over_20_min":9876,"under_2_min":3915,"p95_min":30.82},
)
SOURCE = "https://github.com/devfelipenunes/mobi-1565/actions/runs/46153370236"
METHOD = "Observed inter-vehicle arrival intervals at same service, shape, stop and stop sequence; groups with at least four observations."
LIMITATION = "Descriptive thresholds only; not official headway violations, vehicle bunching or measured planned supply. Sample coverage bias applies."
def evidence(day: date | None = None):
    selected = [dict(row) for row in DAYS if day is None or row["date"] == day.isoformat()]
    fields = ("rows","intervals","over_20_min","under_2_min")
    return {"schema_version":1,"kind":"historical","source":SOURCE,"method":METHOD,"limitation":LIMITATION,"days":selected,"totals":{k:sum(row[k] for row in selected) for k in fields}}
