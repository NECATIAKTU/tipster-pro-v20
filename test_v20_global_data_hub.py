import unittest
from v20_global_data_hub import merge,build
class HubTests(unittest.TestCase):
 def test_real(self):
  r=build('2026-12-14'); self.assertEqual(len(r['owner_counts']),10); self.assertGreater(len(r['records']),0); self.assertFalse(r['production']); self.assertEqual(r['remote_candidates'],[])
 def test_conflict(self):
  a=dict(league='eng.1',match_date='2025-01-01',home='A',away='B',home_goals=1,away_goals=0)
  self.assertEqual(len(merge([a],[a],'2026-01-01')[0]),1)
  self.assertEqual(merge([a],[dict(a,home_goals=2)],'2026-01-01')[0],[])
 def test_future(self):
  a=dict(league='eng.1',match_date='2026-01-01',home='A',away='B',home_goals=1,away_goals=0)
  self.assertEqual(merge([a],[],'2026-01-01')[0],[])
