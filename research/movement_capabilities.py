"""D26/D29/D30: conservative observed displacement and velocity-unit plausibility."""
import argparse,json,math,statistics
from collections import defaultdict,Counter
from pathlib import Path
from research.data_cycles import GPS,fetch,ts,quant
from research.network_replay_cycles import batches
from research.projected_replay import load_shapes
from research.replay_data_cycles import xy
def evaluate(rows,shapes):
    groups=defaultdict(dict);conflicts=set();c=Counter();reported=defaultdict(list)
    for obj in rows:
        end=ts(obj["minuto_utc"])+60
        for r in obj["registros"]:
            c["rows"]+=1;v=r.get("id_veiculo");t=ts(r.get("datetime"))
            if not v or t is None or t>=end or end-t>300:c["invalid_or_stale_time"]+=1;continue
            try:
                lat,lon=float(r["latitude"]),float(r["longitude"])
                if not math.isfinite(lat) or not math.isfinite(lon) or not -90<=lat<=90 or not -180<=lon<=180:raise ValueError()
                x,y=xy(lat,lon)
            except (ValueError,TypeError,KeyError):c["bad_coordinate"]+=1;continue
            try:
                speed=float(r.get("velocidade"))
                if not math.isfinite(speed) or speed<0:speed=None
            except (TypeError,ValueError):speed=None
            s=r.get("shape_id") or "";line=r.get("servico") or ""
            item=(s,line,x,y,speed,str(r.get("modo") or "unknown"))
            if t in groups[v]:
                c["duplicate"]+=1
                old=groups[v][t]
                if old[:4]!=item[:4]:conflicts.add((v,t))
                continue
            groups[v][t]=item
    distance=0.;shape_distance=0.;velocity_pairs=defaultdict(list);stops=0
    for v,rs in groups.items():
        prev=None;stationary_start=None
        for t,item in sorted(rs.items()):
            if (v,t) in conflicts:prev=None;stationary_start=None;continue
            s,line,x,y,vel,mode=item;sh=shapes.get(s)
            p=sh.project(x,y,prev[5][1] if prev and prev[1][0]==s and prev[5] else None,radius=60) if sh else None
            if prev:
                t0,old,x0,y0,v0,p0=prev;dt=t-t0;d=math.hypot(x-x0,y-y0)
                if old[0]!=s or old[1]!=line or old[5]!=mode:c["context_change"]+=1;stationary_start=None
                elif not 5<=dt<=60:c["time_gap_excluded"]+=1;stationary_start=None
                elif d/dt>35:c["implausible_displacement_excluded"]+=1;stationary_start=None
                else:
                    c["accepted_pairs"]+=1;distance+=d
                    if p and p0 and 0<=p[1]-p0[1]<=35*dt:
                        c["valid_shape_progress_pairs"]+=1;shape_distance+=p[1]-p0[1]
                    if 10<=dt<=30 and 15<=d and 3<=d/dt*3.6<=100 and vel is not None and v0 is not None and 0<vel<=100 and 0<v0<=100:
                        # Endpoint mean vs displacement-derived average; not a calibrated speed reference.
                        avg=(vel+v0)/2;actual=d/dt*3.6;velocity_pairs[mode].append((abs(avg-actual),abs(avg*3.6-actual)))
                    if d<=10:
                        if stationary_start is None:stationary_start=t0
                        if t-stationary_start>=180:c["stationary_episode_threshold_crossings"]+=1;stationary_start=t
                    else:stationary_start=None
            prev=(t,item,x,y,vel,p)
    c["conflicting_vehicle_timestamps"]=len(conflicts);c["vehicles"]=len(groups)
    return {"counts":dict(c),"chord_km_accepted_pairs":round(distance/1000,2),"shape_progress_km_accepted_pairs":round(shape_distance/1000,2),"speed_unit_comparison":{m:{"pairs":len(a),"mae_if_kmh":round(statistics.mean(x[0] for x in a),2),"mae_if_mps":round(statistics.mean(x[1] for x in a),2)} for m,a in velocity_pairs.items()},"caveat":"Offline unique timestamp pairs, excludes conflict/gaps/jumps/context changes. Approximate projected displacement, not total distance, billable mileage or lower bound under GPS noise. Stationary threshold crossings are repeated 180s segments, not incident counts. Speed unit plausibility, no confirmed unit or safety labels."}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("day",choices=list(GPS));d=p.parse_args().day;result=evaluate(batches(fetch("historico/gps-2026-11-"+d+".jsonl.xz",GPS[d])),load_shapes(None));result["day"]=d;Path("movement.json").write_text(json.dumps(result,indent=2));print("MOVEMENT:"+json.dumps(result,separators=(",",":")))
