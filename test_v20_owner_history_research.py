import unittest
from v20_owner_history_research import research
class Test(unittest.TestCase):
 def test_support(self):
  h=[dict(lig='eng.1',ev='A',dep='B',tarih=f'2026-01-{i:02}T12:00:00+00:00',ev_gol=2,dep_gol=1) for i in range(1,31)]
  f=dict(id='a',fixture=dict(lig='eng.1',ev='A',dep='B',tarih='2026-02-02T12:00:00+00:00'),predictions={})
  r=research(h,[f],'2026-02-01T00:00:00+00:00'); self.assertEqual(len(r['rows']),1); self.assertEqual(r['rows'][0]['owner'],'PUSULA X'); self.assertNotIn('1.5',r['rows'][0]['probabilities']); self.assertFalse(r['rows'][0]['publish'])
  self.assertEqual(len(research(h,[f],'2026-01-02T00:00:00+00:00')['rows']),0)
  f['fixture']['lig']='esp.1'; self.assertEqual(len(research(h,[f],'2026-02-01T00:00:00+00:00')['rows']),0)
