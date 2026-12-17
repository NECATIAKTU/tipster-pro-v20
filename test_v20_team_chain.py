import copy,unittest
from datetime import datetime,timezone
from v20_team_registry import audit,team_id
from v20_acceptance_runner import validate_team_chain
from v20_dvm_gate import eligible_fixtures
NOW=datetime(2026,12,14,tzinfo=timezone.utc)
class TeamChain(unittest.TestCase):
 def setUp(self):
  self.h=[dict(lig='eng.1',ev='Man United',dep='Chelsea',tarih='2026-12-01T12:00:00Z')]
  self.b=dict(gecmis={},karantina={},fikstur={'a':dict(lig_kodu='eng.1',ev_sahibi='Manchester United',deplasman='Chelsea',tarih='2026-12-15T12:00:00Z',durum='SCHEDULED')})
  self.a={'eng.1':{'Manchester United':'Man United'}}
 def report(self): return audit(self.h,eligible_fixtures(self.b,NOW),self.a,NOW)
 def check(self,r): validate_team_chain(self.h,self.b,self.a,r,NOW)
 def test_valid(self): self.check(self.report())
 def test_scope(self): self.assertNotEqual(team_id('eng.1','Chelsea'),team_id('eng.2','Chelsea'))
 def test_tamper(self):
  r=self.report();r['rows'][0]['team_ids']['home']='wrong'
  with self.assertRaises(RuntimeError): self.check(r)
 def test_quarantine(self):
  r=self.report();self.b['karantina']['a']=[]
  with self.assertRaises(RuntimeError): self.check(r)
 def test_unmatched(self):
  self.b['fikstur']['a']['deplasman']='Unknown';r=self.report();self.assertIsNone(r['rows'][0]['team_ids']);self.check(r)
 def test_wrong_history(self):
  r=self.report();self.h=[]
  with self.assertRaises(RuntimeError): self.check(r)
