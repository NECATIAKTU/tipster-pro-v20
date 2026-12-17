import unittest
from v20_global_identity_audit import audit
class TestAudit(unittest.TestCase):
 def test_anchor(self):
  h=dict(lig='a',tarih='2025-01-01',ev='A',dep='B',ev_gol=2,dep_gol=1)
  r=dict(league='a',match_date='2025-01-01',home='A',away='B FC',home_goals=2,away_goals=1)
  x=audit([h],[[r,r]]); self.assertEqual(len(x['candidates']),1); self.assertEqual(x['leagues']['a']['alternative'],1); self.assertEqual(x['automatic_merges'],0)
  self.assertFalse(audit([h],[[dict(r,league='b')]])['candidates'])
  self.assertFalse(audit([h,dict(h,dep='C')],[[r]])['candidates'])
