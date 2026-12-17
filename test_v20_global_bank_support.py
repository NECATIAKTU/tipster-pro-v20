import unittest
from v20_global_bank_support import inventory,main
class TestBank(unittest.TestCase):
 def test_real(self):
  rows,r=main(); self.assertEqual(r['extra_aliases'],23); self.assertFalse(r['production']); self.assertTrue(all(x['precision']=='date' for x in rows))
 def test_conflict(self):
  a=dict(league='x',match_date='2020-01-01',home='a',away='b',home_goals=1,away_goals=0)
  rows,r=inventory([],[[a,dict(a,home_goals=2)]],{}); self.assertEqual(rows,[]); self.assertEqual(len(r['conflicts']),1)
 def test_scope(self):
  a=dict(league='x',match_date='2020-01-01',home='a',away='b',home_goals=1,away_goals=0)
  rows,r=inventory([],[[a,a,dict(a,league='rus.1')]],{('y','a'):'c'}); self.assertEqual(len(rows),1); self.assertEqual(rows[0]['home'],'a')
