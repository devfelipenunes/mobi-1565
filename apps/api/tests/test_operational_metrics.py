import json,tempfile,unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from mobility.operational_ingest import open_store,persist,stamp
from mobility.operational_projection import Shape,xy
from mobility.operational_metrics import materialize,replay,latest

START=datetime(2026,11,28,18,0,tzinfo=timezone.utc)
class TestPilotMetrics(unittest.TestCase):
    def test_prefix_and_atomic_publication(self):
        with tempfile.TemporaryDirectory() as root:
            db=open_store(Path(root)/"db.sqlite")
            try:
                sh=Shape([xy(-22.9,-43.2),xy(-22.9,-43.19)])
                sh.stops=[(500,"stop")]
                shapes={"s":sh};meta={"s":("r",0,{"stop":1})}
                def observation(vehicle,seconds,lon,receipt):
                    t=START+timedelta(seconds=seconds)
                    c=START+timedelta(seconds=receipt)
                    p=dict(vehicle_token=vehicle,line="301",route_id="r",direction_id=0,shape_id="s",
                       latitude=-22.9,longitude=lon,observed_at=stamp(t))
                    fp=vehicle+str(seconds)
                    persist(db,dict(mode="bus",minute=stamp(t.replace(second=0)),collected=stamp(c),state="observed",
                      pages=1,received=1,rejected=0,providers={},rows={fp:(stamp(t),json.dumps(p))}))
                for vehicle,base in (("a",0),("b",120)):
                    observation(vehicle,base+5,-43.199,base+10)
                    observation(vehicle,base+25,-43.193,base+30)
                cutoff=START+timedelta(minutes=5)
                before=materialize(db,"bus",cutoff,shapes,meta,"test",5)
                self.assertEqual(before["estimated_passages"],2)
                self.assertEqual(before["observed_intervals"],1)
                self.assertFalse(before["coverage_verified"])
                self.assertEqual(latest(db,"bus")["estimated_passages"],2)
                observation("c",240,-43.199,330)
                self.assertEqual(replay(db,"bus",START,cutoff,shapes,meta,"test"),before)
                self.assertNotIn("vehicle_token",json.dumps(latest(db,"bus")))
            finally:db.close()
