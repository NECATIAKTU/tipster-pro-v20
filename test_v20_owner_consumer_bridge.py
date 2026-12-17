import unittest
from v20_owner_consumer_bridge import deliver
from v20_motor_bank_adapter import MotorBankAdapter
class BridgeTests(unittest.TestCase):
 def setUp(self):
  self.f=dict(lig='eng.1',ev='A',dep='B',tarih='2026-12-15T12:00:00Z')
  self.a=MotorBankAdapter([dict(league='eng.1',match_date=f'2026-11-{i:02}',home='A',away='B',home_goals=2,away_goals=1) for i in range(1,31)])
 def test_consumer(self):
  self.assertEqual(deliver(self.a,'PUSULA X',self.f,'2026-12-14',180)['status'],'CALCULATED')
 def test_owner(self):
  with self.assertRaises(ValueError): deliver(self.a,'ATLAS X',self.f,'2026-12-14',180)
 def test_future(self):
  with self.assertRaises(ValueError): deliver(self.a,'PUSULA X',self.f,'2026-12-16',180)
 def test_no_publish(self):
  self.assertFalse(deliver(self.a,'PUSULA X',self.f,'2026-12-14',180)['publish'])
if __name__=='__main__': unittest.main()
