import unittest
from mobility.gtfs_association_audit import infer
from mobility.operational_projection import Shape
class TestShadow(unittest.TestCase):
    def test_unique_and_abstention(self):
        a=("r",0,"a","301");b=("r",0,"b","301")
        shapes={"a":Shape([(0,0),(1000,0)]),"b":Shape([(0,100),(1000,100)])}
        ctx={("r",0):{a,b}}
        self.assertEqual(infer("r",0,(500,0),ctx,set(),shapes),(a,"shadow_match"))
        self.assertEqual(infer("r",0,(500,50),ctx,set(),shapes),(None,"ambiguous_geometry"))
        self.assertEqual(infer("r",0,(500,0),ctx,{("r",0)},shapes),(None,"incomplete_context"))
        self.assertEqual(infer("r",0,(500,0),ctx,set(),{"a":shapes["a"]}),(None,"missing_geometry"))
        self.assertEqual(infer("r",1,(500,0),ctx,set(),shapes),(None,"no_route_direction"))
