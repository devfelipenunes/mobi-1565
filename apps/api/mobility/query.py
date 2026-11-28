"""Explicitly enabled live vehicle sample. No arbitrary upstream URL or hidden dates."""
from datetime import datetime,timezone
from .domain import Mode
from .adapters.feeds import ITSFeed
from .adapters.http import JsonClient
from .adapters.resilience import ResilientReader
from .ports import FeedState

# No raw-response cache here: receipt timestamp must reflect original ingestion.
reader=ResilientReader(JsonClient(frozenset({"its.mobilidade.rio"}),timeout_s=4),ttl_s=0,attempts=1,min_interval_s=1)
MODES={"bus":Mode.BUS,"brt":Mode.BRT,"tram":Mode.TRAM}

def vehicle_sample(mode:str,limit:int):
    feed=ITSFeed(reader,MODES[mode],lambda:datetime.now(timezone.utc),limit)
    result=feed.read()
    features=[]
    for row in result.records:
        features.append({"type":"Feature","geometry":row.point.geojson(),"properties":{
            "mode":row.mode.value,"source":row.provenance.source,
            "observed_at":row.provenance.observed_at.isoformat() if row.provenance.observed_at else None,
            "received_at":row.provenance.received_at.isoformat()}})
    return {"type":"FeatureCollection","features":features,"state":result.state.value,
            "source":"its","sample":True,"has_more":bool(result.next_cursor)}
