import unittest
from datetime import datetime, timezone
from v20_team_identity import canonical
from v20_kabul import merge
from v20_dvm_gate import eligible_fixtures, blocked_keys, is_blocked
NOW=datetime(2026,12,14,tzinfo=timezone.utc)
class IdentityTests(unittest.TestCase):
 def test_scope(self):
  self.assertEqual(canonical('ger.2','VfL Osnabruck'),'VfL Osnabrück')
  self.assertEqual(canonical('ger.3','VfL Osnabruck'),'VfL Osnabruck')
 def test_merge(self):
  r=dict(lig='ger.2',ev='VfL Osnabruck',dep='B',tarih='2026-12-01T12:00:00Z',ev_gol=2,dep_gol=1)
  rows,q,bad=merge([('a',[r]),('b',[dict(r,ev='VfL Osnabrück')])],NOW)
  self.assertEqual(len(rows),1); self.assertEqual(rows[0]['ev'],'VfL Osnabrück'); self.assertEqual(rows[0]['kaynaklar'],['a','b'])
 def test_conflict(self):
  r=dict(lig='eng.1',ev='Manchester United',dep='B',tarih='2026-12-01T12:00:00Z',ev_gol=2,dep_gol=1)
  rows,q,bad=merge([('a',[r]),('b',[dict(r,ev='Man United',ev_gol=3)])],NOW)
  self.assertFalse(rows); self.assertEqual(len(q),1)
 def test_fixture(self):
  r=dict(lig_kodu='eng.1',ev_sahibi='Manchester United',deplasman='B',tarih='2026-12-15T12:00:00Z',durum='SCHEDULED')
  b=dict(gecmis={},fikstur={'a':r,'b':dict(r,ev_sahibi='Man United')},karantina={})
  f=eligible_fixtures(b,NOW); self.assertEqual(len(f),1); self.assertEqual(f['a']['ev_sahibi'],'Man United')
  b['karantina']['a']=[]; self.assertFalse(eligible_fixtures(b,NOW))
 def test_cycle(self):
  with self.assertRaises(ValueError): canonical('x','A',{'x':{'A':'B','B':'A'}})
