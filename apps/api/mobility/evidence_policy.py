# Runtime copy of research/evidence_policy.py at 1b74da27; parity checked on the full historical catalog.
"""R19: explicit retrospective evidence levels; never a calibrated probability."""
import math
def classify(row,minimum_prior=3):
    required=("interval_s","nominal_s","prior_intervals","prior_median_s","dual_reference")
    if any(k not in row for k in required):return "indeterminate"
    d,h,n,med,dual=(row[k] for k in required)
    if not all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) for x in (d,h,n)) or h<=0 or d<=0 or n<0 or int(n)!=n or not isinstance(dual,bool):return "indeterminate"
    if d<=2*h:return "outside_nominal_candidate"
    if n<3:
        return "nominal_only_no_history" if med is None and not dual else "indeterminate"
    if not isinstance(med,(int,float)) or isinstance(med,bool) or not math.isfinite(med) or med<=0:return "indeterminate"
    historical=d>max(1200,2*med)
    if dual!=historical:return "indeterminate"
    if n<minimum_prior:return "nominal_only_insufficient_history"
    return "dual_supported" if historical else "nominal_only_history_disagrees"

def episode_review(episode,observations,minimum_prior=3,minimum_stops=3):
    if len(observations)!=episode["observations"] or len({x["id"] for x in observations})!=len(observations):return "indeterminate"
    if any(any(x.get(k)!=episode.get(k) for k in ("date","line","direction_id","shape_id")) for x in observations):return "indeterminate"
    labels=[classify(x,minimum_prior) for x in observations]
    if any(x in ("indeterminate","outside_nominal_candidate") for x in labels):return "indeterminate"
    supported_stops={x["stop_sequence"] for x,label in zip(observations,labels) if label=="dual_supported"}
    if len(supported_stops)>=minimum_stops:return "dual_multistop_review"
    if supported_stops:return "dual_limited_review"
    return "nominal_review"
