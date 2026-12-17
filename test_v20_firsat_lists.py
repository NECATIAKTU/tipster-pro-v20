import unittest
from datetime import datetime, timezone, timedelta
from v20_kabul import lock, LINES
from v20_lists import snapshot, eligible

class FirsatLists(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,14,tzinfo=timezone.utc)
        self.locks={}
    def add(self,i,engine='A'):
        return lock(self.locks,engine,str(i),(self.now+timedelta(hours=2)).isoformat(),{k:75 if float(k)<=2.5 else 40 for k in LINES},self.now)
    def test_alternatives_unique_and_disjoint(self):
        for i in range(45): self.add(i)
        self.add(44,'B')
        s=snapshot({},self.locks,self.now)['lists']; ids=[r['id'] for r in s['FIRSAT']]
        self.assertEqual(len(ids),20); self.assertEqual(len(set(ids)),20)
        self.assertFalse(set(ids)&{r['id'] for g in s['YILDIZ'].values() for r in g})
    def test_invalid_probability_isolated(self):
        self.add('bad')['probabilities']['2.5']=float('nan'); self.add('good')
        self.assertEqual([r['id'] for r in eligible(self.locks.values(),self.now,168)],['good'])
    def test_inconsistent_lock_excluded(self):
        self.add('bad')['choice']='3.5 UST'; self.add('good')
        self.assertEqual([r['id'] for r in eligible(self.locks.values(),self.now,168)],['good'])
