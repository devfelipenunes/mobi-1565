import json
import urllib.request
def get(url, max_bytes=32*1024*1024):
    req=urllib.request.Request(url, headers={"User-Agent":"mobi-1565-research/0.2"})
    with urllib.request.urlopen(req, timeout=25) as r:
        body=r.read(max_bytes+1)
    if len(body)>max_bytes: raise ValueError("size limit")
    return body

from collections import Counter
def assess(info,status):
    i={str(r["station_id"]):r for r in info};s={str(r["station_id"]):r for r in status}
    flags=Counter(); totals=Counter()
    for k in i.keys()&s.keys():
        a,b=i[k],s[k]; bikes=b.get("num_vehicles_available"); docks=b.get("num_docks_available"); cap=a.get("capacity")
        if type(bikes) is not int or type(docks) is not int or min(bikes,docks)<0:
            flags["invalid_counts"]+=1; continue
        totals["available_bikes"]+=bikes;totals["available_docks"]+=docks
        if not (b.get("is_installed") and b.get("is_renting") and b.get("is_returning")):
            flags["not_fully_operational"]+=1;continue
        flags["operational"]+=1
        if bikes==0: flags["empty"]+=1
        if docks==0: flags["full"]+=1
        if bikes<=2: flags["at_most_two_bikes"]+=1
        if docks<=2: flags["at_most_two_docks"]+=1
        if type(cap) is int and cap>0:
            if bikes+docks>cap: flags["counts_over_capacity"]+=1
            if bikes/cap<=.15: flags["low_bike_ratio"]+=1
            if docks/cap<=.15: flags["low_dock_ratio"]+=1
        else: flags["unknown_capacity"]+=1
    return {"info_rows":len(info),"status_rows":len(status),"joined":len(i.keys()&s.keys()),"missing_status":len(i.keys()-s.keys()),"missing_info":len(s.keys()-i.keys()),"totals":dict(totals),"flags":dict(flags)}
def main():
    base="https://riodejaneiro.publicbikesystem.net/customer/gbfs/v3.0/"
    i=json.loads(get(base+"station_information"));s=json.loads(get(base+"station_status"))
    print(json.dumps({"info_updated":i.get("last_updated"),"status_updated":s.get("last_updated"),"summary":assess(i["data"]["stations"],s["data"]["stations"]),"caveat":"Snapshot availability is not unmet demand; redistribution requires vehicles, travel costs and history."},indent=2))
if __name__=="__main__":main()
