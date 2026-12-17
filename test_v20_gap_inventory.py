import unittest
from datetime import date,timedelta
from v20_gap_inventory import inventory
class GapInventory(unittest.TestCase):
    def test_excludes_same_day_future_other_league(self):
        d=date(2026,1,1); h=('a','home'); a=('b','away'); target=(d,'x',h,a,1,1)
        rows=[target,(d+timedelta(days=1),'x',h,a,2,2),(d-timedelta(days=1),'y',h,a,1,1),(d-timedelta(days=181),'x',h,a,1,1),(d-timedelta(days=180),'x',h,a,1,1)]
        r=inventory(rows,{target}); self.assertEqual(r['matches'][0]['league_prior'],1); self.assertEqual(r['matches'][0]['home_prior'],1); self.assertEqual(r['reasons'],{'league_history':1})
    def test_empty(self): self.assertEqual(inventory([],set())['remaining'],0)
    def test_team_gap(self):
        d=date(2026,1,1); h=('a','home'); a=('b','away'); t=(d,'x',h,a,0,0)
        rows=[(d-timedelta(days=i+1),'x',('c','third'),('d','fourth'),1,1) for i in range(30)]
        self.assertEqual(inventory(rows,{t})['reasons'],{'team_history':1})
