import json,tempfile,unittest
from pathlib import Path
from datetime import datetime,timedelta,timezone
from mobility.operational_ingest import open_store,persist,stamp
from mobility.operational_projection import Shape,xy
from mobility.operational_checkpoint import advance
from mobility.operational_metrics import latest
START=datetime(2026,11,28,18,0,tzinfo=timezone.utc)
class TestCheckpoint(unittest.TestCase):
    def test_restart_atomic_and_idempotent(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"db.sqlite"
            db=open_store(path)
            sh=Shape([xy(-22.9,-43.2),xy(-22.9,-43.19)]);sh.stops=[(500,"stop")]
            args=({"s":sh},{"s":("r",0,{"stop":1})},"test")
            for v,base in (("a",0),("b",120)):
                for sec,lon in ((5,-43.199),(25,-43.193)):
                    t=START+timedelta(seconds=base+sec);c=t+timedelta(seconds=5)
                    raw=json.dumps(dict(vehicle_token=v,line="301",route_id="r",direction_id=0,shape_id="s",
                      latitude=-22.9,longitude=lon,observed_at=stamp(t)))
                    persist(db,dict(mode="bus",minute=stamp(t.replace(second=0)),collected=stamp(c),state="observed",pages=1,
                      received=1,rejected=0,providers={},rows={v+str(sec):(stamp(t),raw)}))
            advance(db,"bus",START+timedelta(minutes=2),*args,bootstrap=2)
            db.close();db=open_store(path)
            try:
                end=START+timedelta(minutes=5)
                result=advance(db,"bus",end,*args)
                self.assertEqual(result["estimated_passages"],2)
                self.assertEqual(result["observed_intervals"],1)
                self.assertEqual(result,advance(db,"bus",end,*args))
                with self.assertRaises(ValueError):advance(db,"bus",end,*args[:2],"other")
                self.assertEqual(latest(db,"bus")["estimated_passages"],2)
                self.assertEqual(db.execute("SELECT count(*) FROM operational_buckets").fetchone()[0],5)
                db.execute("UPDATE operational_checkpoint SET digest='bad'");db.commit()
                with self.assertRaises(ValueError):advance(db,"bus",end,*args)
                self.assertEqual(latest(db,"bus")["estimated_passages"],2)
            finally:db.close()
