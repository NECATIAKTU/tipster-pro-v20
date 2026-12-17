import unittest
from datetime import datetime,timezone,timedelta
from v20_kabul import lock,LINES
from v20_lists import snapshot
class PowerMatching(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,14,12,tzinfo=timezone.utc); self.locks={}
    def add(self,e,m,line=2.5):
        lock(self.locks,e,m,(self.now+timedelta(hours=2)).isoformat(),{k:80 if float(k)<=line else 40 for k in LINES},self.now)
    def test_reassign(self):
        self.add('A','shared',3.5); self.add('A','other'); self.add('B','shared')
        p=snapshot({},self.locks,self.now,['A','B'])['lists']['POWER_X']
        self.assertTrue(p['complete']); self.assertEqual([(r['engine'],r['id']) for r in p['items']],[('A','other'),('B','shared')])
    def test_chain(self):
        self.add('A','a',3.5); self.add('A','b'); self.add('B','b',3.5); self.add('B','c'); self.add('C','a')
        p=snapshot({},self.locks,self.now)['lists']['POWER_X']; self.assertTrue(p['complete']); self.assertEqual(len({r['id'] for r in p['items']}),3)
    def test_missing_and_frozen(self):
        self.add('A','a'); a={}; p=snapshot(a,self.locks,self.now,['A','B']); self.add('B','b'); self.assertEqual(snapshot(a,self.locks,self.now,['A','B']),p); self.assertEqual(p['lists']['POWER_X']['missing_engines'],['B'])
