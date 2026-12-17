import unittest
from datetime import datetime,timedelta,timezone
from v20_mersin_candidates import candidates
class CandidateTests(unittest.TestCase):
    def setUp(self):
        t=datetime(2026,1,1,tzinfo=timezone.utc)
        self.rows=[dict(lig='L',ev='A' if i%2 else 'C',dep='B' if i%2 else 'D',ev_gol=3 if i%2 else 0,dep_gol=1,tarih=(t+timedelta(days=i)).isoformat()) for i in range(40)]
        self.f=dict(lig='L',ev='A',dep='B',tarih=(t+timedelta(days=41)).isoformat())
    def test_vectors(self):
        out=candidates(self.f,self.rows,90)
        for pair in out.values():
            for p in pair: self.assertTrue(all(0<=x<=1 for x in p) and all(a>=b for a,b in zip(p,p[1:])))
    def test_match_specific(self):
        other=dict(self.f,ev='C',dep='D')
        for name in ('PUSULA','TEMPO'): self.assertNotEqual(candidates(self.f,self.rows,90)[name][1],candidates(other,self.rows,90)[name][1])
    def test_future_excluded(self):
        self.assertEqual(candidates(self.f,self.rows,90),candidates(self.f,self.rows+[dict(self.rows[0],tarih=self.f['tarih'],ev_gol=99)],90))
    def test_insufficient(self): self.assertIsNone(candidates(self.f,self.rows[:10],90))
