import unittest
from datetime import datetime,timezone
from mobility.adapters.resilience import ResilientReader
from mobility.adapters.http import FeedUnavailable, InvalidPayload
from mobility.domain import SourceRef, StationAvailability, Provenance
from mobility.quality_metrics import summarize

class Tests(unittest.TestCase):
    def test_retry_cache_and_rate(self):
        time=[0.0]
        class Reader:
            calls=0
            def read(self,url):
                self.calls+=1
                if self.calls==1: raise FeedUnavailable(retryable=True)
                return {"values":[1]}
        reader=Reader()
        policy=ResilientReader(reader,ttl_s=1,min_interval_s=.35,clock=lambda:time[0],pause=lambda seconds:time.__setitem__(0,time[0]+seconds))
        first=policy.read("https://example.test/a")
        first["values"].append(2)
        self.assertEqual(policy.read("https://example.test/a"),{"values":[1]})
        self.assertEqual(reader.calls,2)
        self.assertGreaterEqual(time[0],.35)
        time[0]+=2
        policy.read("https://example.test/a")
        self.assertEqual(reader.calls,3)
    def test_nonretryable(self):
        class Reader:
            calls=0
            def read(self,url):
                self.calls+=1
                raise FeedUnavailable("HTTP 429")
        r=Reader()
        with self.assertRaises(FeedUnavailable): ResilientReader(r).read("https://example.test/")
        self.assertEqual(r.calls,1)
    def test_quality(self):
        now=datetime(2026,11,28,tzinfo=timezone.utc)
        r=StationAvailability(SourceRef("gbfs","001"),0,None,Provenance("gbfs",now,now))
        u=StationAvailability(SourceRef("gbfs","002"),None,0,Provenance("gbfs",None,now))
        s=summarize([r,r,u],now,60)
        self.assertEqual((s.total,s.distinct_entities,s.duplicate_observations,s.unknown_availability_fields),(3,2,1,3))
        self.assertEqual(s.timestamp_states,{"fresh":2,"unknown":1})
