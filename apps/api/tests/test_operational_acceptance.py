import tempfile,unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from mobility.operational_ingest import open_store
from scripts.audit_operational_pilot import audit
class TestAcceptance(unittest.TestCase):
    def test_empty_day_not_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            db=open_store(Path(d)/"pilot.sqlite")
            try:
                end=datetime(2026,11,28,18,tzinfo=timezone.utc)
                result=audit(db,end-timedelta(days=1),end)
                self.assertEqual(result["states"],{"not_collected":1440})
                self.assertTrue(result["24h_elapsed"])
                self.assertFalse(result["production_accepted"])
            finally:db.close()
