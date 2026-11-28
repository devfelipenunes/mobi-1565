import unittest
from mobility.cco_geometry import geometry,candidate_geometry
from mobility.investigation import page
from mobility.investigation_snapshot import RAW_SHA256
from fastapi import HTTPException
class Tests(unittest.TestCase):
    def test_exact_geometry(self):
        d=geometry();self.assertEqual(d["mapped_observations"],4274);self.assertEqual(d["mapped_stops"],1728)
        rows=page("items")["items"];result=candidate_geometry(",".join(x["id"] for x in rows),RAW_SHA256)
        self.assertEqual(len(result["points"]),25)
        self.assertEqual([x["stop_id"] for x in result["points"]],[x["stop_id"] for x in rows])
        for p in result["points"]:self.assertEqual([p["longitude"],p["latitude"]],d["coordinates"][p["stop_id"]])
    def test_invalid_and_missing(self):
        x=page("items")["items"][0]["id"]
        for ids,snapshot,code in [(x,"a"*64,409),(x+","+x,RAW_SHA256,400),("a"*24,RAW_SHA256,404)]:
            with self.assertRaises(HTTPException) as e:candidate_geometry(ids,snapshot)
            self.assertEqual(e.exception.status_code,code)
