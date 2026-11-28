import unittest
from research.episode_supply import episodes
from research.traceable_catalog import pack
class Tests(unittest.TestCase):
    def test_members(self):
        rows=[dict(context=("006","s","0"),seq=i,start=i*10,end=1000+i*10,pair=("v","w"),id=str(i)) for i in (1,2,3)]
        r=episodes(rows,include_members=True)
        self.assertEqual(len(r),1)
        self.assertEqual(r[0]["member_ids"],["1","2","3"])
        self.assertNotIn("pair",r[0])
        self.assertNotIn("member_ids",episodes(rows)[0])
    def test_pack(self):
        self.assertEqual(pack({"b":1,"a":2}),pack({"a":2,"b":1}))
