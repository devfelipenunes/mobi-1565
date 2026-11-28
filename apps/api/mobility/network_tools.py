"""Deterministic transfer candidate and quality tools; no routing claims."""
from dataclasses import asdict
from .network import transfer_candidates
from .quality_metrics import summarize
from .domain import utc

def transfer_tool(origin,points,radius_m=500,limit=10):
    points=tuple(points)
    matches=transfer_candidates(origin,points,radius_m,limit)
    return {"matches":[{"id":p.ref.identifier,"namespace":p.ref.namespace,"mode":p.mode.value,"distance_m":d} for p,d in matches],
      "evidence":{"sample_count":len(points),"method":"straight-line proximity; no walking or service validation"}}

def quality_tool(records,cutoff,max_age_s):
    cutoff=utc(cutoff)
    eligible=tuple(r for r in records if r.provenance.received_at<=cutoff)
    return {"quality":asdict(summarize(eligible,cutoff,max_age_s)),"evidence":{"cutoff":cutoff.isoformat(),"sample_count":len(eligible),"method":"observations received by cutoff; future and unknown timestamps reported"}}
