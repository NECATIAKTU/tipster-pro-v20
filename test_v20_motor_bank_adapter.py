import unittest
from v20_motor_bank_adapter import MotorBankAdapter
from motor_ulke_filtresi import sahip,DAGILIM
class TestAdapter(unittest.TestCase):
 def test_scope_and_date(self):
  l='eng.1'; m=sahip(l); a=MotorBankAdapter([dict(league=l,match_date='2026-12-13',home='a',away='b',home_goals=2,away_goals=1),dict(league=l,match_date='2026-12-14',home='a',away='b',home_goals=1,away_goals=0)])
  for d in (90,150,180,365):
   rows=a.get(m,l,'2026-12-14',d); self.assertEqual(len(rows),1); self.assertEqual(rows[0]['precision'],'date'); self.assertNotIn('tarih',rows[0]); self.assertEqual(a.dispatch(m,l,'2026-12-14',len,d),1)
  with self.assertRaises(ValueError): a.get(next(x for x in DAGILIM if x!=m),l,'2026-12-14')
  with self.assertRaises(ValueError): a.get(m,l,'2026-12-14',1)
