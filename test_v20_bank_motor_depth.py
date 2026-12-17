import unittest
from v20_bank_motor_depth import depth
class TestDepth(unittest.TestCase):
 def test_scope(self):
  r=dict(league='eng.1',match_date='2026-12-13',home='a',away='b'); x=depth([r,r,dict(r,league='ger.1'),dict(r,match_date='2026-12-14'),dict(r,league='xxx.1')],'2026-12-14'); self.assertEqual(x['motors']['PUSULA X']['matches'],1); self.assertEqual(x['motors']['TEMPO X']['matches'],1); self.assertEqual(x['unassigned'],1)
 def test_window(self):
  r=dict(league='eng.1',match_date='2026-01-01',home='a',away='b'); x=depth([r],'2026-12-14')['motors']['PUSULA X']; self.assertEqual(x['90'],0); self.assertEqual(x['365'],1)
