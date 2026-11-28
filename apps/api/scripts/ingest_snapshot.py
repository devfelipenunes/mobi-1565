"""One bounded local source sample. Run with PYTHONPATH=. from apps/api."""
import argparse
from datetime import datetime,timezone
from mobility.adapters.feeds import ITSFeed,GBFSFeed
from mobility.adapters.http import JsonClient
from mobility.storage import LocalSnapshots
from mobility.ingestion import ingest,eligible_for_refresh
from mobility.domain import Mode

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",choices=["its.bus","its.brt","its.vlt","gbfs"],required=True)
    p.add_argument("--db",required=True)
    p.add_argument("--min-interval",type=int,default=60)
    a=p.parse_args()
    clock=lambda:datetime.now(timezone.utc)
    reader=JsonClient(frozenset({"its.mobilidade.rio","riodejaneiro.publicbikesystem.net"}),timeout_s=8)
    modes={"its.bus":Mode.BUS,"its.brt":Mode.BRT,"its.vlt":Mode.TRAM}
    feed=GBFSFeed(reader,clock) if a.source=="gbfs" else ITSFeed(reader,modes[a.source],clock)
    with LocalSnapshots(a.db) as store:
        last=store.history(a.source,clock(),1)
        if not eligible_for_refresh(last[0].captured_at if last else None,clock(),a.min_interval):
            print("skipped: refresh interval");return
        print(ingest(store,a.source,feed,clock).payload)
if __name__=="__main__":main()
