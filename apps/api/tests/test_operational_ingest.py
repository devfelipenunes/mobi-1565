import tempfile
import unittest
from datetime import datetime,timezone,timedelta
from pathlib import Path
from urllib.parse import parse_qs,urlparse
from mobility.operational_ingest import collect_minute,open_store,persist,status,prune

NOW=datetime(2026,11,28,18,30,tzinfo=timezone.utc)
MINUTE=NOW-timedelta(minutes=3)
KEY=b"x"*32
def page(rows,cursor=None,provider="ok"):
    return {"minuto_utc":MINUTE.isoformat(),"data":rows,"next_cursor":cursor,"providers_status":{"p":provider}}
def row():
    return {"modo":"onibus","fornecedor":"p","id_veiculo":"private-test-id","latitude":-22.9,"longitude":-43.2,
      "datetime":MINUTE.isoformat(),"datetime_servidor":MINUTE.isoformat(),"servico":"301","direction_id":0}
class Reader:
    def __init__(self,pages): self.pages=iter(pages); self.queries=[]
    def read(self,url):
        self.queries.append(parse_qs(urlparse(url).query))
        return next(self.pages)
class TestOperationalIngest(unittest.TestCase):
    def test_pinned_pagination_and_idempotence(self):
        r=Reader([page([row()],"cursor"),page([row()])])
        result=collect_minute(r,"bus",MINUTE,KEY,lambda:NOW)
        self.assertEqual(result["state"],"observed")
        self.assertEqual(result["received"],2)
        self.assertEqual(len(result["rows"]),1)
        self.assertEqual(r.queries[0]["minuto_utc"],r.queries[1]["minuto_utc"])
        self.assertEqual(r.queries[1]["cursor"],["cursor"])
        with tempfile.TemporaryDirectory() as d:
            db=open_store(Path(d)/"db.sqlite")
            persist(db,result);persist(db,result)
            self.assertEqual(db.execute("select count(*) from observations").fetchone()[0],1)
            self.assertNotIn("private-test-id",db.execute("select payload from observations").fetchone()[0])
            self.assertEqual(status(db,NOW)["sources"][0]["age_seconds"],180)
            prune(db,NOW+timedelta(days=8),7)
            self.assertEqual(db.execute("select count(*) from observations").fetchone()[0],0)
            db.close()
    def test_pending_is_not_zero_fleet(self):
        result=collect_minute(Reader([page([],provider="pending")]),"bus",MINUTE,KEY,lambda:NOW)
        self.assertEqual(result["state"],"pending")
    def test_page_limit_and_invalid_record(self):
        bad=row();bad["latitude"]=500
        result=collect_minute(Reader([page([bad],"next")]),"bus",MINUTE,KEY,lambda:NOW,max_pages=1)
        self.assertEqual(result["state"],"incomplete")
        self.assertEqual(result["rejected"],1)
    def test_wrong_minute(self):
        p=page([]);p["minuto_utc"]=NOW.isoformat()
        self.assertEqual(collect_minute(Reader([p]),"bus",MINUTE,KEY,lambda:NOW)["state"],"invalid")
