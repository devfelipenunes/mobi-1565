import unittest
from mobility.cco_replay import replay
from mobility.line_catalog import catalog_page
class Tests(unittest.TestCase):
    def test_replay(self):
        d=replay();self.assertEqual(len(d["frames"]),90);self.assertEqual(d["frames"][-1]["cumulative_estimated_passages"],75067)
        self.assertEqual(sum(x["estimated_passages_available"] for x in d["frames"]),75067)
        d["frames"].clear();self.assertEqual(len(replay()["frames"]),90)
    def test_search(self):
        r=catalog_page(0,25,"483");self.assertGreater(r["total"],0)
        self.assertTrue(all("483" in " ".join((x["id"],x["short_name"],x["long_name"])) for x in r["items"]))
