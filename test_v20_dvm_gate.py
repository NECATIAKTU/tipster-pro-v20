import unittest
from datetime import datetime,timezone
from v20_dvm_gate import blocked_keys, eligible_fixtures, identity, is_blocked
from v20_dvm_audit import inspect
from v20_team_registry import audit
class SharedGate(unittest.TestCase):
 def setUp(self):
  self.now=datetime(2026,12,14,tzinfo=timezone.utc)
  self.f=dict(lig_kodu='ger.2',ev_sahibi='VfL Osnabrück',deplasman='A',tarih='2026-12-15T12:00:00Z',durum='SCHEDULED',ev_gol=None,dep_gol=None)
  self.b=dict(gecmis={},fikstur={'x':self.f},karantina={},ana_sistem_baglantisi=False)
 def test_shared(self):
  self.b['karantina']['x']=[]
  self.assertEqual(inspect(self.b,self.now)['eligible_fixture_ids'],[])
  self.assertEqual(audit([],eligible_fixtures(self.b,self.now),{},self.now)['rows'],[])
 def test_cross_source(self):
  self.b['karantina']['x']=[]
  other=dict(lig='ger.2',ev='VfL Osnabruck',dep='A',tarih='2026-12-15T13:00:00Z')
  self.assertTrue(is_blocked(None,other,blocked_keys(self.b)))
 def test_other_league(self):
  self.b['karantina']['x']=[]
  self.assertFalse(is_blocked(None,dict(self.f,lig_kodu='ger.3'),blocked_keys(self.b)))
 def test_duplicate(self):
  self.b['fikstur']['y']=dict(self.f)
  self.assertEqual(len(eligible_fixtures(self.b,self.now)),1)
 def test_finished(self):
  self.b['gecmis']['y']=dict(self.f,durum='FINISHED',ev_gol=2,dep_gol=1)
  self.assertFalse(eligible_fixtures(self.b,self.now))
 def test_score_conflict(self):
  self.b['gecmis']={'a':dict(self.f,durum='FINISHED',ev_gol=2,dep_gol=1),'b':dict(self.f,durum='FINISHED',ev_gol=3,dep_gol=1)}
  self.assertIn(identity(self.f),blocked_keys(self.b))
 def test_invalid_fixture(self):
  self.f['ev_gol']=1
  self.assertFalse(eligible_fixtures(self.b,self.now))
