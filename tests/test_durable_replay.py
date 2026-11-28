import tempfile,unittest
from pathlib import Path
from research.durable_replay import DurableReplay,InjectedFailure
class Tests(unittest.TestCase):
    def test_transaction(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"s.db"
            def open_db():return DurableReplay(p,{},"source","geometry")
            s=open_db();a={"minuto_utc":"2026-11-21T13:00:00Z","registros":[]}
            for phase in ("after_compute","after_output","before_commit"):
                with self.assertRaises(InjectedFailure):s.apply(a,phase)
                s.close();s=open_db();self.assertEqual(s.counts(),(0,0))
            with self.assertRaises(InjectedFailure):s.apply(a,"after_commit")
            s.close();s=open_db();self.assertEqual(s.counts(),(1,0))
            self.assertTrue(s.apply(a)["duplicate"])
            with self.assertRaises(ValueError):s.apply({**a,"registros":[{}]})
            with self.assertRaises(ValueError):s.apply({**a,"minuto_utc":"2026-11-21T13:02:00Z"})
            self.assertFalse(s.apply({**a,"minuto_utc":"2026-11-21T13:01:00Z"})["duplicate"])
            s.close()
            with self.assertRaises(ValueError):DurableReplay(p,{},"other","geometry")
