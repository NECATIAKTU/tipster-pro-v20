import unittest
from v20_owner_gap_plan import plan
class TestPlan(unittest.TestCase):
    def test_scope(self):
        r=plan({'motors':{'A':[{'league':'nor.2','status':'missing'},{'league':'eng.1','status':'present'},{'league':'fin.2','status':'missing'}]}})
        self.assertEqual(len(r),2)
        self.assertEqual(r[0]['catalogue'],['norway','2025_no2'])
        self.assertIsNone(r[1]['catalogue'])
        self.assertFalse(any(x['downloaded'] or x['production'] for x in r))
