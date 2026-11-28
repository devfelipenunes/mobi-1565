import unittest,io,zipfile
from research.demand_schema import inspect_csv
class T(unittest.TestCase):
    def test_csv(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:z.writestr("a.csv","month;count\n2025-05;100\n")
        self.assertEqual(inspect_csv(b.getvalue())[0]["rows"],1)
