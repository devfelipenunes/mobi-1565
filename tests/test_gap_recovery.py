import unittest
from research.gap_recovery import decide
class Shape:
    def project(self,*args,**kwargs):return (0,0)
class Tests(unittest.TestCase):
    def test_no_reuse_after_loss(self):
        from datetime import datetime,timezone
        origin=datetime(2026,11,21,13,tzinfo=timezone.utc).timestamp()
        def iso(t):return datetime.fromtimestamp(t,timezone.utc).isoformat()
        minutes=[]
        for i in range(20):
            t=origin+i*60
            rows=[] if 5<=i<8 else [dict(id_veiculo=v,shape_id="s",datetime=iso(t),latitude=-22.9,longitude=-43.2) for v in ("a","b")]
            minutes.append(dict(minuto_utc=iso(t),registros=rows))
        k=("s","p");keys={k:[("trip",36000,41400,300,"0")]}
        events={k:[(origin,origin+60,"a")]}
        old=decide(minutes,{"s":Shape()},keys,events,events,0,False)
        new=decide(minutes,{"s":Shape()},keys,events,events,0,False,True)
        self.assertGreater(old["counts"]["unique_starts"],0)
        self.assertEqual(new["counts"].get("unique_starts",0),0)
        self.assertGreater(new["counts"]["recovery_abstention"],0)
        # A genuinely new passage after recovery allows evaluation again.
        events[k].append((origin+9*60,origin+10*60,"b"))
        recovered=decide(minutes,{"s":Shape()},keys,events,events,0,False,True)
        self.assertGreater(recovered["counts"]["eligible"],new["counts"]["eligible"])
