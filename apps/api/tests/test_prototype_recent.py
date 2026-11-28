import unittest
from datetime import datetime,timezone,timedelta
from urllib.error import HTTPError
from google.transit import gtfs_realtime_pb2 as pb
from mobility.prototype_recent import RecentCache,decode_frame
NOW=datetime(2026,11,28,19,0,tzinfo=timezone.utc)
def feed():
    f=pb.FeedMessage();f.header.gtfs_realtime_version="2.0"
    for i,(name,age,lat) in enumerate([("raw-a",10,-22.9),("raw-a",20,-22.8),("raw-b",181,-22.9),("raw-c",10,-22.9),("raw-c",10,-22.8)]):
        e=f.entity.add();e.id=str(i);v=e.vehicle;v.vehicle.id=name;v.timestamp=int(NOW.timestamp())-age;v.position.latitude=lat;v.position.longitude=-43.2
    return f.SerializeToString()
class Tests(unittest.TestCase):
    def test_latest_conflicts_and_age(self):
        p=decode_frame(feed(),NOW);self.assertEqual(len(p),1);self.assertEqual(set(p[0]),{"id","latitude","longitude","observed_at"});self.assertNotIn("raw-",str(p))
    def test_cache_and_cooldown(self):
        t=[0];calls=[]
        def fetch():
            calls.append(1)
            if len(calls)==2:raise HTTPError("https://example.org",429,"limit",None,None)
            return feed()
        c=RecentCache(fetch,lambda:NOW+timedelta(seconds=t[0]),lambda:t[0])
        self.assertEqual(c.read()["state"],"recent");t[0]=59;self.assertEqual(c.read()["total"],1);self.assertEqual(len(calls),1)
        t[0]=60;self.assertEqual(c.read()["state"],"rate_limited");self.assertIsNone(c.read()["total"]);t[0]=359;self.assertEqual(c.read()["state"],"rate_limited");self.assertEqual(len(calls),2)
        t[0]=360;self.assertEqual(c.read()["state"],"no_recent_observations");self.assertEqual(len(calls),3)
    def test_invalid_feed_is_not_zero(self):
        c=RecentCache(lambda:b"bad",lambda:NOW,lambda:0);self.assertEqual(c.read()["state"],"unavailable");self.assertIsNone(c.read()["total"])
