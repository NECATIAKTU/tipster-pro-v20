import unittest
from datetime import datetime, timezone
from v20_team_registry import audit
from guvenli_eslestirme import match_team
NOW=datetime(2026,12,14,tzinfo=timezone.utc)
H=[dict(lig='eng.1',ev='Man United',dep='Chelsea',tarih='2026-12-01T12:00:00Z')]
F=dict(lig_kodu='eng.1',ev_sahibi='Man United',deplasman='Chelsea',tarih='2026-12-15T12:00:00Z',durum='SCHEDULED')
class TeamAudit(unittest.TestCase):
 def run_audit(self, **kw): return audit(H,{'x':dict(F,**kw)}, {},NOW)
 def test_exact(self): self.assertEqual(self.run_audit()['counts'],{'matched':1})
 def test_cross_league(self): self.assertEqual(self.run_audit(lig_kodu='eng.2')['counts'],{'no_history':1})
 def test_expired(self): self.assertEqual(self.run_audit(tarih='2026-12-13T12:00:00Z')['counts'],{'expired':1})
 def test_same_team(self): self.assertEqual(self.run_audit(deplasman='Man United')['counts'],{'review':1})
 def test_no_activation(self): self.assertFalse(self.run_audit()['rows'][0]['production_eligible'])
 def test_empty(self): self.assertEqual(match_team('!!!',['???'],'eng.1')['status'],'unmatched')
 def test_alias_conflict(self): self.assertEqual(match_team('Ajax',['Ajax','Feyenoord'],'ned.1',{'ned.1':{'Ajax':'Feyenoord'}})['status'],'ambiguous')

 def test_approved_spelling_merge(self):
  teams=['VfL Osnabruck','VfL Osnabrück']; aliases={'ger.2':{teams[0]:teams[1]}}
  self.assertEqual(match_team(teams[0],teams,'ger.2',aliases)['team'],teams[1])
  self.assertEqual(match_team(teams[1],teams,'ger.2',aliases)['team'],teams[1])
  self.assertEqual(match_team(teams[0],teams,'ger.3',aliases)['status'],'ambiguous')
 def test_unapproved_third_spelling(self):
  teams=['VfL Osnabruck','VfL Osnabrück','VFL OSNABRUCK']; aliases={'ger.2':{teams[0]:teams[1]}}
  self.assertEqual(match_team(teams[0],teams,'ger.2',aliases)['status'],'ambiguous')
