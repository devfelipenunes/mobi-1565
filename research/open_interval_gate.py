"""Causal evidence policy; coverage proxy is necessary, not sufficient for proving a gap."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Passage:
    observed:float
    available:float
def classify(now,passages,nominal_s,coverage_known,coverage_good,minimum=600):
    if not coverage_known or not coverage_good:return "indeterminate"
    if nominal_s is None or nominal_s<=0:return "indeterminate"
    eligible=[p for p in passages if p.observed<=p.available<=now]
    if not eligible:return "indeterminate"
    last=max(p.observed for p in eligible)
    return "candidate" if now-last>max(2*nominal_s,minimum) else "normal"
