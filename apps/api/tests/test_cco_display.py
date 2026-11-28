import unittest
from mobility.cco_display import network,positions,network_asset,positions_asset
class Tests(unittest.TestCase):
    def test_network(self):
        n=network("","");self.assertEqual(n["total"],961);self.assertEqual(n["route_count"],494)
        self.assertGreater(network("483","")["total"],0);self.assertLess(network("483","")["total"],961)
    def test_positions(self):
        self.assertEqual(len(positions_asset()["frames"]),18)
        p=positions(0,"");self.assertEqual(p["total"],2768)
        self.assertTrue(all(set(x)<=set(("id","longitude","latitude","mode")) for x in p["points"]))
        self.assertEqual(positions(17,"")["total"],2744)

    def test_minute_frames_parity_and_integrity(self):
        from mobility.cco_display import minute_positions,minute_segment,MINUTE_ASSETS
        self.assertEqual(sum(len(f["points"]) for i in range(5) for f in minute_segment(i)["frames"]),248453)
        for i in range(18):
            old=positions(i,"");new=minute_positions(i*5,"")
            self.assertEqual(old["available_at"],new["available_at"])
            self.assertEqual(old["points"],new["points"])
            self.assertEqual(positions(i,"301")["points"],minute_positions(i*5,"301")["points"])
        for i in (0,17,18,35,36,53,54,71,72,89):
            d=minute_positions(i,"");self.assertEqual(d["frame"],i);self.assertEqual(d["frame_count"],90);self.assertEqual(d["snapshot_sha256"],MINUTE_ASSETS[i//18].RAW_SHA256)
            self.assertEqual(d["total"],len(d["points"]));self.assertTrue(all(set(p)<={"id","longitude","latitude","mode"} for p in d["points"]))
        self.assertEqual(minute_positions(89,"not-a-line")["total"],0)
        from fastapi import HTTPException
        with self.assertRaises(HTTPException):minute_positions(90,"")
