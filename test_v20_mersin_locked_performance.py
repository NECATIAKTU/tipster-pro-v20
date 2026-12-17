import unittest
from copy import deepcopy
from v20_mersin_locked_performance import audit
class LockedTest(unittest.TestCase):
    def setUp(self):
        self.r={'lig':'eng.1','id':'eng.1|1','tarih':'2026-01-02T12:00Z','kilit_zamani':'2026-01-01T12:00Z','hesaplama_zamani':'2026-01-01T11:00Z','ev_sahibi':'A','deplasman':'B','motorlar':{'PUSULA X':{'2.5':70,'kilitli_secim':'2.5'}}}
        self.h={'lig':'eng.1','id':'1','tarih':self.r['tarih'],'ev':'A','dep':'B','ev_gol':2,'dep_gol':1}
    def runaudit(self, rs=None, hs=None):
        return audit([self.r] if rs is None else rs,[self.h] if hs is None else hs,'2026-01-03T12:00Z')['PUSULA X']
    def test_correct(self): self.assertEqual(self.runaudit()['correct'],1)
    def test_wrong(self):
        self.h['dep_gol']=0; self.assertEqual(self.runaudit()['incorrect'],1)
    def test_no_pick(self):
        del self.r['motorlar']['PUSULA X']['kilitli_secim']; self.assertIsNone(self.runaudit()['success'])
    def test_duplicate(self): self.assertEqual(self.runaudit([self.r,deepcopy(self.r)])['invalid_lock'],2)
    def test_wrong_team(self):
        self.h['ev']='C'; self.assertEqual(self.runaudit()['result_mismatch'],1)
    def test_pending(self): self.assertEqual(self.runaudit(hs=[])['pending'],1)
    def test_ambiguous(self): self.assertEqual(self.runaudit(hs=[self.h,self.h])['ambiguous_result'],1)
if __name__=='__main__': unittest.main()
