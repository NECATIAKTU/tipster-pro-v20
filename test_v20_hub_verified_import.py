import unittest
from v20_hub_verified_import import integrate
from v20_europe_source_scope import plan
from motor_ulke_filtresi import sahip
class TestImport(unittest.TestCase):
 def setUp(self):
  self.g={'motors':{sahip('nor.2'):[{'league':'nor.2','status':'missing'}]}}
  self.p=plan(self.g)[0]; self.a={(self.p['league'],self.p['url']):{'A':'a','B':'b'}}
  self.r=dict(league='nor.2',match_date='2025-12-01',home='A',away='B',home_goals=2,away_goals=1)
 def run_import(self,base,rows,approvals):
  return integrate(base,[dict(self.p,status='downloaded',records=rows)],self.g,approvals,'2026-01-01')
 def test_approved(self):
  rows,feed,a=self.run_import([], [self.r,self.r],self.a); self.assertEqual(a['added'],1); self.assertEqual(len(feed.get(sahip('nor.2'),'nor.2','2026-01-01')),1)
 def test_unapproved(self):
  self.assertEqual(self.run_import([], [self.r],{})[2]['added'],0)
 def test_preserve(self):
  rows,_,a=self.run_import([self.r],[dict(self.r,home_goals=4)],self.a); self.assertEqual(rows[0]['home_goals'],2); self.assertEqual(a['conflicts'],1)
 def test_wrong_league(self):
  self.assertEqual(self.run_import([], [dict(self.r,league='eng.1')],self.a)[2]['added'],0)
