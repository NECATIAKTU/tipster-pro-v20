import unittest
from v20_owner_bank_feed import OwnerFeed
from motor_ulke_filtresi import sahip
class TestFeed(unittest.TestCase):
    def test_feed(self):
        r=dict(league='eng.1',match_date='2026-12-13',home='a',away='b',home_goals=2,away_goals=1)
        f=OwnerFeed([r,r,dict(r,match_date='2026-12-14')]); m=sahip('eng.1')
        self.assertEqual(f.dispatch(m,'eng.1','2026-12-14',len),1)
        with self.assertRaises(ValueError): f.get('invalid','eng.1','2026-12-14')
        with self.assertRaises(ValueError): OwnerFeed([r,dict(r,home_goals=3)])
