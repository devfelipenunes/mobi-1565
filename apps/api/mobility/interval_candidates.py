"""Retrospective candidates, not confirmed contractual violations or live alerts."""
from collections import defaultdict
from datetime import datetime,timezone
from hashlib import sha256
from heapq import nlargest
from statistics import median

def detect(rows,max_candidates=40):
    if not 1<=max_candidates<=200:raise ValueError("candidate limit")
    groups=defaultdict(set)
    for r in rows:
        keys=("servico","shape_id","stop_id","stop_sequence","chegada_observada","id_veiculo")
        if not all(r.get(k) for k in keys):continue
        t=datetime.fromisoformat(r["chegada_observada"].replace("Z","+00:00"))
        if t.tzinfo is None:raise ValueError("naive observation")
        groups[tuple(r[k] for k in keys[:4])].add((t,r["id_veiculo"]))
    def candidates():
        for (line,shape,stop,sequence),group in groups.items():
            if len(group)<4:continue
            obs=sorted(group)
            pairs=[(x,y,(y[0]-x[0]).total_seconds()) for x,y in zip(obs,obs[1:]) if x[1]!=y[1] and y[0]>x[0]]
            if not pairs:continue
            med=median(p[2] for p in pairs)
            for x,y,seconds in pairs:
                kind="long_interval" if seconds>1200 else "short_interval" if seconds<120 else None
                if kind is None:continue
                ts=y[0].astimezone(timezone.utc).isoformat()
                key=sha256("|".join((line,shape,stop,sequence,x[0].isoformat(),ts,kind)).encode()).hexdigest()[:20]
                yield {"id":key,"kind":kind,"line":line,"shape_id":shape,"stop_id":stop,"stop_sequence":sequence,"first_arrival":x[0].astimezone(timezone.utc).isoformat(),"second_arrival":ts,"interval_seconds":seconds,"group_observations":len(group),"group_median_seconds":med,"historical":True,"state":"candidate","basis":"observed arrivals; distinct vehicles; retrospective comparison"}
    return nlargest(max_candidates,candidates(),key=lambda c:(abs(c["interval_seconds"]-c["group_median_seconds"]),c["id"]))

def investigate(event):
    """Deterministic evidence tool, not an LLM and not an official decision."""
    if event["state"]!="candidate" or not event["historical"]:raise ValueError("unsupported evidence")
    return {"event_id":event["id"],"method":"deterministic-evidence-tool-v1","findings":[{"metric":"observed_interval_seconds","value":event["interval_seconds"]},{"metric":"group_median_seconds","value":event["group_median_seconds"]},{"metric":"group_observations","value":event["group_observations"]}],"limitations":["No confirmed planned interval or direction mapping","Arrival records do not establish all fleet movements","Historical sample cannot support a current public warning"],"recommendation":"review_only","requires_human":True,"public_notice_allowed":False}
