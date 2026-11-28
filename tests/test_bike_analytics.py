import unittest
from research.bike_analytics import assess
class TestBikes(unittest.TestCase):
    def test_join_and_empty(self):
        p=assess([{"station_id":"a","capacity":10},{"station_id":"b","capacity":10}],[{"station_id":"a","num_vehicles_available":0,"num_docks_available":10,"is_installed":True,"is_renting":True,"is_returning":True}])
        self.assertEqual(p["joined"],1);self.assertEqual(p["missing_status"],1);self.assertEqual(p["flags"]["empty"],1)
    def test_closed_not_empty(self):
        p=assess([{"station_id":"a","capacity":10}],[{"station_id":"a","num_vehicles_available":0,"num_docks_available":0,"is_installed":False}])
        self.assertNotIn("empty",p["flags"])
