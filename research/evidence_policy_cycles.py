"""Retrospective support/abstention matrix; no independent truth labels."""
import json
from pathlib import Path
from collections import Counter
from research.evidence_policy import classify,episode_review
def run():
    from mobility.investigation import _catalog
    data,ids,episodes=_catalog();variants={}
    for minimum_prior in (3,5,10,20):
        labels=Counter(classify(x,minimum_prior) for x in ids.values())
        assert sum(labels.values())==4274 and not labels["indeterminate"]
        day={d:dict(Counter(classify(x,minimum_prior) for x in ids.values() if x["date"]==d)) for d in sorted({x["date"] for x in ids.values()})}
        for stops in (2,3,5):
            components=[x for x in episodes.values() if x["kind"]=="nominal_long"]
            reviews=Counter(episode_review(e,[ids[i] for i in e["member_ids"]],minimum_prior,stops) for e in components)
            assert sum(reviews.values())==891 and not reviews["indeterminate"]
            variants[f"history{minimum_prior}:stops{stops}"]={"observations":dict(labels),"by_day":day,"nominal_components":dict(reviews)}
    assert variants["history3:stops3"]["observations"]["dual_supported"]==1560
    return {"variants":variants,"caveat":"Support tiers based on historical sample size and agreement, not calibrated confidence or field precision. Nominal components are used once; dual components overlap. Number of distinct stop sequences is a persistence proxy, not independent evidence. No safety, financial or passenger claims; no automatic alert."}
if __name__=="__main__":
    r=run();Path("evidence-policy.json").write_text(json.dumps(r,indent=2));print("EVIDENCE_POLICY:"+json.dumps(r,separators=(",",":")))
