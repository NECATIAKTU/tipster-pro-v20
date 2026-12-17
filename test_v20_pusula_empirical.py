import unittest
from datetime import datetime,timedelta,timezone
from v20_pusula_empirical import predict
class EmpiricalTest(unittest.TestCase):
    def setUp(self):
        t=datetime(2026,1,1,tzinfo=timezone.utc)
        self.f=dict(lig='x',ev='A',dep='B',tarih=t.isoformat())
        self.rows=[dict(lig='x',ev='A',dep='B',ev_gol=i%5,dep_gol=1,tarih=(t-timedelta(days=i+1)).isoformat()) for i in range(40)]
    def test_vector(self):
        p=predict(self.f,self.rows,30); self.assertEqual(len(p),6); self.assertTrue(all(0<=x<=1 for x in p)); self.assertTrue(all(a>=b for a,b in zip(p,p[1:])))
    def test_future(self):
        self.assertEqual(predict(self.f,self.rows,30),predict(self.f,self.rows+[dict(self.f,ev_gol=100,dep_gol=100)],30))
    def test_missing(self):
        self.assertIsNone(predict(self.f,self.rows[:20],30))
    def test_other_league(self):
        self.assertEqual(predict(self.f,self.rows,30),predict(self.f,self.rows+[dict(r,lig='y',ev_gol=100) for r in self.rows],30))
    def test_order(self):
        self.assertEqual(predict(self.f,self.rows,30),predict(self.f,list(reversed(self.rows)),30))
if __name__=='__main__': unittest.main()
