import unittest
from datetime import date
from research.contextual_regularity import active_services,reference,ewt
class Tests(unittest.TestCase):
    def test_calendar(self):
        row={"service_id":"x","start_date":"20261101","end_date":"20261130","saturday":"1"}
        self.assertEqual(active_services([row],[],date(2026,11,7)),{"x"})
        self.assertEqual(active_services([row],[{"service_id":"x","date":"20261107","exception_type":"2"}],date(2026,11,7)),set())
        self.assertEqual(active_services([row],[{"service_id":"y","date":"20261107","exception_type":"1"}],date(2026,11,7)),{"x","y"})
    def test_reference(self):
        x=("t",0,900,300,"0")
        self.assertEqual(reference([x],0,600),("valid",x))
        self.assertEqual(reference([x],0,900)[0],"outside_band")
        self.assertEqual(reference([x,("t2",0,900,300,"0")],0,600)[0],"ambiguous")
    def test_wait(self):
        self.assertAlmostEqual(ewt([120,1080],600)/60,3.2)
        self.assertEqual(ewt([600,600],600),0)
        self.assertIsNone(ewt([],600))
