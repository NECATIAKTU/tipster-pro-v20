import unittest
from v20_motor_league_gaps import diagnose
class Tests(unittest.TestCase):
 def test_missing_stale_present(self):
  def r(l,d): return dict(league=l,match_date=d,home='a',away='b')
  rows=[r('eng.1','2026-01-01'),r('eng.1','2026-01-01'),r('eng.2','2024-01-01'),r('eng.3','2026-12-14')]
  out=diagnose(rows,[dict(kod=l) for l in ['eng.1','eng.2','eng.3','rus.1']],'2026-12-14')
  self.assertEqual([(x['status'],x['history']) for x in out['motors']['PUSULA X']],[('present',1),('stale',1),('missing',0)])
  self.assertFalse(out['production'])
 def test_passive(self):
  self.assertEqual(diagnose([], [{'kod':'eng.1','pasif_arsiv':True}], '2026-12-14')['motors']['PUSULA X'],[])
