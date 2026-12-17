import unittest
from datetime import datetime,timezone,timedelta
from v20_kabul import merge,pick,lock,LINES
class Acceptance(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,14,tzinfo=timezone.utc)
        self.r=dict(lig='eng.1',ev='A',dep='B',tarih='2026-12-10T12:00:00Z',ev_gol=2,dep_gol=1)
    def test_merge(self):
        rows,q,bad=merge([('a',[self.r]),('b',[self.r])],self.now); self.assertEqual(len(rows),1); self.assertEqual(rows[0]['kaynaklar'],['a','b'])
    def test_conflict(self):
        rows,q,bad=merge([('a',[self.r]),('b',[dict(self.r,ev_gol=3)]),('c',[self.r])],self.now); self.assertFalse(rows); self.assertEqual(len(q),1)
    def test_future(self):
        self.assertFalse(merge([('a',[dict(self.r,tarih='2027-01-01T00:00:00Z')])],self.now)[0])
    def test_no_escape(self): self.assertEqual(pick(dict(zip(LINES,[99,60,40,20,10,5]))),'RISKLI')
    def test_highest(self): self.assertEqual(pick(dict(zip(LINES,[99,90,70,65,10,5]))),'4.5 UST')
    def test_bad_vector(self):
        with self.assertRaises(ValueError): pick(dict(zip(LINES,[90,95,70,60,10,5])))
    def test_lock(self):
        a={}; p=dict(zip(LINES,[99,90,70,50,10,5])); k=(self.now+timedelta(days=1)).isoformat(); r=lock(a,'x','1',k,p,self.now,[2,2]); self.assertEqual(r,lock(a,'x','1',k,{},self.now+timedelta(days=2)))
    def test_score_conflict(self):
        self.assertEqual(lock({},'x','1',(self.now+timedelta(days=1)).isoformat(),dict(zip(LINES,[99,90,70,50,10,5])),self.now,[1,0])['choice'],'3.5 UST')
        self.assertEqual(lock({},'x','1',(self.now+timedelta(days=1)).isoformat(),dict(zip(LINES,[99,90,70,50,10,5])),self.now)['choice'],'3.5 UST')
    def test_late(self):
        with self.assertRaises(ValueError): lock({},'x','1',self.now.isoformat(),{},self.now)
if __name__=='__main__': unittest.main()
