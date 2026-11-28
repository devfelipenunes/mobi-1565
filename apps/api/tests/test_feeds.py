import unittest
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlsplit
from mobility.adapters.feeds import ITSFeed, GBFSFeed
from mobility.adapters.http import JsonClient, FeedUnavailable, InvalidPayload
from mobility.domain import Mode
from mobility.ports import FeedState

NOW = datetime(2026, 11, 28, 14, tzinfo=timezone.utc)

class FakeReader:
    def __init__(self, payload):
        self.payload = payload
        self.url = None
    def read(self, url):
        self.url = url
        if isinstance(self.payload, Exception):
            raise self.payload
        return self.payload

class AdapterTests(unittest.TestCase):
    def test_its_normalizes_and_preserves_id(self):
        reader = FakeReader({"providers_status": {"a":"ok"}, "data":[{"id_veiculo":"001","latitude":-22.9,"longitude":-43.2,"datetime":"2026-11-28T10:59:00-03:00"}],"next_cursor":"next"})
        result = ITSFeed(reader, Mode.BUS, lambda: NOW).read("a&b")
        self.assertEqual(result.state, FeedState.DATA)
        self.assertEqual(result.records[0].vehicle.identifier, "001")
        self.assertEqual(result.records[0].provenance.observed_at.minute, 59)
        self.assertEqual(result.records[0].provenance.observed_at.hour, 13)
        self.assertEqual(parse_qs(urlsplit(reader.url).query)["cursor"], ["a&b"])
        self.assertEqual(result.next_cursor, "next")

    def test_its_states(self):
        for payload, state in [({"providers_status":{},"data":[]}, FeedState.EMPTY), ({"providers_status":{},"data":[{}]}, FeedState.INVALID), (FeedUnavailable(), FeedState.UNAVAILABLE), (InvalidPayload(), FeedState.INVALID)]:
            self.assertEqual(ITSFeed(FakeReader(payload), Mode.BRT, lambda: NOW).read().state, state)

    def test_gbfs_unknown_is_not_zero(self):
        p = {"data":{"stations":[{"station_id":"a","num_vehicles_available":0,"num_docks_available":None}]}}
        r = GBFSFeed(FakeReader(p), lambda: NOW).read()
        self.assertEqual(r.state, FeedState.DATA)
        self.assertEqual(r.records[0].bikes, 0)
        self.assertIsNone(r.records[0].docks)
        self.assertIsNone(r.records[0].provenance.observed_at)

    def test_gbfs_invalid(self):
        p = {"data":{"stations":[{"station_id":"a","num_vehicles_available":-1}]}}
        self.assertEqual(GBFSFeed(FakeReader(p), lambda: NOW).read().state, FeedState.INVALID)

    def test_http_disallows_untrusted_hosts(self):
        client = JsonClient(frozenset({"its.mobilidade.rio"}))
        for url in ["http://its.mobilidade.rio/", "https://example.com/", "https://its.mobilidade.rio:444/"]:
            with self.assertRaises(ValueError):
                client.read(url)
