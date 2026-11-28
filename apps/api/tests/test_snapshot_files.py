import base64
import gzip
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from mobility.snapshot_files import verified_raw
from mobility.investigation import _catalog
from mobility.cco_display import network_asset,positions_asset
from mobility.cco_geometry import geometry
from scripts.export_historical_assets import export
from scripts.backup_operational import backup
from mobility.operational_ingest import open_store

class TestSnapshotFiles(unittest.TestCase):
    def test_verified_external_and_fail_closed(self):
        raw=b'{"a":1}'
        sha=hashlib.sha256(raw).hexdigest()
        packed=base64.b64encode(gzip.compress(raw)).decode()
        self.assertEqual(verified_raw(packed,sha,len(raw),100,1000,directory=""),raw)
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/(sha+".json")
            with self.assertRaises(FileNotFoundError):verified_raw(packed,sha,len(raw),100,1000,directory=d)
            path.write_bytes(raw)
            self.assertEqual(verified_raw("",sha,len(raw),100,1000,directory=d),raw)
            path.write_bytes(b'{"a":2}')
            with self.assertRaises(ValueError):verified_raw(packed,sha,len(raw),100,1000,directory=d)
    def test_actual_asset_parity(self):
        loaders=(_catalog,network_asset,positions_asset,geometry)
        def clear():
            for loader in loaders:loader.cache_clear()
        try:
            with patch.dict("os.environ",{"MOBILITY_SNAPSHOT_DIR":""}):
                clear();baseline=[loader() for loader in loaders]
            with tempfile.TemporaryDirectory() as d:
                self.assertEqual(len(export(d)),4)
                self.assertEqual(len(export(d)),4)
                with patch.dict("os.environ",{"MOBILITY_SNAPSHOT_DIR":d}):
                    clear();self.assertEqual([loader() for loader in loaders],baseline)
        finally:clear()
    def test_backup(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/"source.sqlite";dest=Path(d)/"backup.sqlite"
            db=open_store(source)
            try:
                backup(source,dest)
                self.assertTrue(dest.exists())
                with self.assertRaises(ValueError):backup(source,dest)
                copy=open_store(dest)
                try:self.assertEqual(copy.execute("PRAGMA integrity_check").fetchone()[0],"ok")
                finally:copy.close()
            finally:db.close()
