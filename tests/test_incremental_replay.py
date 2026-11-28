import unittest
from research.incremental_replay import Engine
class Tests(unittest.TestCase):
    def test_checkpoint(self):
        engine=Engine({})
        obj={"minuto_utc":"2026-11-21T13:00:00Z","registros":[]}
        self.assertEqual(engine.step(obj),[])
        raw,digest=engine.checkpoint()
        other=Engine.restore({},raw,digest)
        self.assertEqual(other.checkpoint(),(raw,digest))
        with self.assertRaises(ValueError):Engine.restore({},raw+b"x",digest)
        with self.assertRaises(ValueError):other.step(obj)
        self.assertEqual(other.step({"minuto_utc":"2026-11-21T13:01:00Z","registros":[]}),[])
