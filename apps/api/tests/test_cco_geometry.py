import unittest
from mobility.cco_geometry import geometry,candidate_geometry,geometry_summary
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

    def test_summary_matches_entire_catalog_and_filters(self):
        for day,line,dual,expected in [("","",False,4274),("","",True,1560),("2026-11-21","483",True,6),("2026-11-07","",True,0)]:
            r=geometry_summary(RAW_SHA256,day,line,dual)
            self.assertEqual(r["total"],expected)
            self.assertEqual(r["total"],page("items",day=day or None,line=line or None,dual_only=dual)["total"])
            self.assertEqual(sum(p["observation_count"] for p in r["points"]),expected)
            self.assertEqual(len({p["id"] for p in r["points"]}),len(r["points"]))
        self.assertEqual(len(geometry_summary(RAW_SHA256,"","",False)["points"]),1728)

    def test_summary_direction_matches_candidate_page(self):
        for direction in ("0","1"):
            r=geometry_summary(RAW_SHA256,"2026-11-21","483",False,direction)
            p=page("items",day="2026-11-21",line="483",direction=direction)
            self.assertEqual(r["total"],p["total"])
            self.assertEqual(r["direction"],direction)
