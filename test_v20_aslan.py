import unittest
from unittest.mock import patch
from v20_aslan import predict
from v20_kabul import LINES
class AslanTests(unittest.TestCase):
    def setUp(self):
        self.f=dict(lig='eng.1',ev='A',dep='B',tarih='2026-12-20T12:00:00+00:00')
        self.rows=[dict(lig='eng.1',ev='A',dep='B',tarih='2026-12-01T12:00:00+00:00',ev_gol=2,dep_gol=1) for i in range(30)]
    @patch('v20_aslan.izin_var',return_value=True)
    def test_independent(self,_):
        p=predict(self.f,self.rows); self.assertEqual(p['status'],'OK'); self.assertNotIn('score',p); self.assertFalse(p['publish']); self.assertEqual(list(p['probabilities']),list(LINES)); self.assertEqual(sorted(p['probabilities'].values(),reverse=True),list(p['probabilities'].values()))
    @patch('v20_aslan.izin_var',return_value=True)
    def test_short(self,_): self.assertEqual(predict(self.f,self.rows[:4])['status'],'INSUFFICIENT_HISTORY')
    @patch('v20_aslan.izin_var',return_value=True)
    def test_future(self,_):
        self.rows[0]['tarih']=self.f['tarih']; self.assertRaises(ValueError,predict,self.f,self.rows)
    @patch('v20_aslan.izin_var',return_value=True)
    def test_other_league(self,_):
        self.rows[0]['lig']='ger.1'; self.assertRaises(ValueError,predict,self.f,self.rows)
    @patch('v20_aslan.izin_var',return_value=True)
    def test_zero(self,_):
        for r in self.rows: r['ev_gol']=r['dep_gol']=0
        p=predict(self.f,self.rows); self.assertEqual(p['choice'],'RISKLI'); self.assertNotIn('score',p)
    @patch('v20_aslan.izin_var',return_value=False)
    def test_scope(self,_): self.assertEqual(predict(self.f,self.rows)['status'],'COUNTRY_FILTER')
