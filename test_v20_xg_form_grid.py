import unittest
from datetime import date, timedelta
from v20_xg_form_grid import compare_form_grid

class GridTest(unittest.TestCase):
    def test_full_and_partial(self):
        rows=[]
        for i in range(15):
            d=date(2025,1,1)+timedelta(days=i)
            for t,v,x,y in [('a','home',1.2,.8),('b','away',.8,1.2)]:
                rows.append(dict(match_id=str(i),date=d,team_id=t,venue=v,xg=x,xga=y))
        target=dict(match_id='t',date='2025-01-20',home_id='a',away_id='b',identity_verified=True,baseline_frozen=True,final_verified=True,total_goals=3,baseline_mean=2.)
        r=compare_form_grid(rows,[target]); self.assertEqual(r['common_matches'],1); self.assertEqual(len(r['common_cohort']),9); self.assertFalse(r['promotion_allowed'])
        r=compare_form_grid(rows[:-2],[target]); self.assertEqual(r['common_matches'],0); self.assertEqual(r['coverage']['5/90'],1); self.assertEqual(r['coverage']['15/90'],0)
    def test_empty(self):
        r=compare_form_grid([],[]); self.assertEqual(r['common_matches'],0); self.assertIsNone(r['coverage']['5/90'])
