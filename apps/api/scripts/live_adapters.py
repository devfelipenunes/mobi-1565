"""Explicit, bounded live checks; outputs counts only, never vehicle identifiers."""
import json
import sys
from datetime import datetime, timezone
from urllib.request import Request, build_opener, HTTPRedirectHandler
from mobility.adapters.http import JsonClient
from mobility.adapters.feeds import ITSFeed, GBFSFeed
from mobility.adapters.arcgis import metro_stations
from mobility.adapters.gtfs import Schedule, vehicle_positions
from mobility.domain import Mode

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args): return None

def binary(url, limit):
    with build_opener(NoRedirect()).open(Request(url, headers={"User-Agent":"mobi-1565/0.1"}), timeout=12) as r:
        body = r.read(limit+1)
    if len(body) > limit: raise ValueError("size limit")
    return body

def run():
    clock = lambda: datetime.now(timezone.utc)
    reader = JsonClient(frozenset({"its.mobilidade.rio", "riodejaneiro.publicbikesystem.net", "pgeo3.rio.rj.gov.br"}))
    def feed_result(feed):
        result = feed.read()
        return {"state":result.state.value, "count":len(result.records)}
    def gis():
        rows, more = metro_stations(reader, limit=2)
        return {"state":"data" if rows else "empty","count":len(rows),"more":more}
    def gtfs_rt(mode, slug):
        records, skipped = vehicle_positions(binary("https://dados.mobilidade.rio/gtfs/realtime/"+slug+"/vehicle-positions",16*1024*1024), mode, "gtfs:"+slug, clock())
        return {"state":"data" if records else "empty","count":len(records),"skipped":skipped}
    def schedule():
        rows = Schedule(binary("https://dados.mobilidade.rio/gtfs/schedule",32*1024*1024), "gtfs:rio").stops()
        try: first = next(rows, None)
        finally: rows.close()
        return {"state":"data" if first else "empty","sample_count":int(first is not None)}
    checks = {"its.bus":lambda:feed_result(ITSFeed(reader,Mode.BUS,clock)), "its.brt":lambda:feed_result(ITSFeed(reader,Mode.BRT,clock)), "its.vlt":lambda:feed_result(ITSFeed(reader,Mode.TRAM,clock)), "gbfs":lambda:feed_result(GBFSFeed(reader,clock)), "arcgis.metro":gis, "gtfs.bus":lambda:gtfs_rt(Mode.BUS,"onibus"), "gtfs.brt":lambda:gtfs_rt(Mode.BRT,"brt"), "gtfs.schedule":schedule}
    report = {}
    for name, check in checks.items():
        try: report[name] = check()
        except Exception as exc: report[name] = {"state":"inconclusive","error_type":type(exc).__name__}
    print(json.dumps(report,indent=2))
if __name__ == "__main__":
    run()
