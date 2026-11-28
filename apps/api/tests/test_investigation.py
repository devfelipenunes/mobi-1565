import unittest
from mobility.investigation import overview,page,detail
class InvestigationTests(unittest.TestCase):
    def test_overview(self):
        x=overview()
        self.assertEqual(x["observations"],4274)
        self.assertEqual(x["rankings"],528)
        self.assertEqual(x["components"],{"nominal_long":891,"dual_long":283})
        self.assertTrue(x["historical_only"])
    def test_filters_and_pages(self):
        x=page("items",dual_only=True)
        self.assertEqual(x["total"],1560)
        self.assertTrue(all(r["dual_reference"] for r in x["items"]))
        y=page("items",25,dual_only=True)
        self.assertFalse({r["id"] for r in x["items"]}&{r["id"] for r in y["items"]})
        self.assertEqual(page("items",day="2026-11-07",dual_only=True)["total"],0)
        self.assertEqual(page("rankings",day="2026-11-14")["total"],184)
        self.assertEqual(page("items",offset=10000)["items"],[])
        first=x["items"][0]
        z=page("items",line=first["line"],direction=first["direction_id"])
        self.assertTrue(all(r["line"]==first["line"] and r["direction_id"]==first["direction_id"] for r in z["items"]))
        self.assertEqual(detail("items",first["id"])["item"],first)
        first["line"]="modified"
        self.assertNotEqual(detail("items",first["id"])["item"]["line"],"modified")
    def test_audit_policy_and_coverage(self):
        from collections import Counter
        all_rows=[]
        for offset in range(0,891,100):
            p=page("episodes",offset=offset,limit=100,kind="nominal_long")
            all_rows.extend(p["items"])
        self.assertEqual(Counter(r["support"] for r in all_rows),{"dual_multistop_review":118,"dual_limited_review":148,"nominal_review":625})
        self.assertTrue(all(r["support"]=="dual_multistop_review" for r in all_rows[:118]))
        self.assertEqual(len({r["id"] for r in all_rows}),891)
        d=page("rankings",day="2026-11-07")
        self.assertEqual(d["reference_coverage"]["intervals"],39969)
        self.assertEqual(d["reference_coverage"]["nominal_reference"],33337)
        r=next(x for x in d["items"] if x["nominal_long"]>0)
        e=page("episodes",day=r["date"],line=r["line"],direction=r["direction_id"],kind="nominal_long")
        self.assertGreater(e["total"],0)
        self.assertEqual(page("episodes",day=r["date"],line=r["line"],direction=r["direction_id"],kind="dual_long")["total"],0)
        x=page("items",episode_id=e["items"][0]["id"])
        self.assertEqual(x["episode_id"],e["items"][0]["id"])
        self.assertEqual(x["reference_coverage"]["days"],["2026-11-07"])
        self.assertTrue(all(i["support"]=="nominal_only_no_history" for i in x["items"]))
    def test_episode_members(self):
        e=page("episodes",kind="dual_long")["items"][0]
        self.assertNotIn("member_ids",e)
        rows=page("items",episode_id=e["id"],limit=100)
        self.assertEqual(rows["total"],e["observations"])
        self.assertTrue(all(x["dual_reference"] and x["line"]==e["line"] for x in rows["items"]))
        self.assertIsNone(page("items",episode_id="missing"))
        self.assertIsNone(detail("episodes","missing"))
try:
    from fastapi.testclient import TestClient
    from main import app
except (ImportError,RuntimeError):
    TestClient=None

@unittest.skipIf(TestClient is None,"HTTP test dependencies missing; API HTTP smoke requires them")
class InvestigationHTTPTests(unittest.TestCase):
    def test_http(self):
        with TestClient(app) as c:
            prefix="/v1/operations/investigations"
            self.assertEqual(c.get(prefix).status_code,200)
            self.assertEqual(c.get(prefix+"/candidates?limit=101").status_code,422)
            self.assertEqual(c.get(prefix+"/rankings?direction=2").status_code,422)
            e=c.get(prefix+"/episodes?kind=dual_long&limit=1").json()["items"][0]
            self.assertEqual(c.get(prefix+"/episodes/"+e["id"]+"/observations").json()["total"],e["observations"])
            self.assertEqual(c.get(prefix+"/candidates/missing").status_code,404)
