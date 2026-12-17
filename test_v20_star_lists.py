import unittest
from datetime import datetime, timezone, timedelta
from v20_kabul import lock, LINES
from v20_lists import snapshot

class StarLists(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,14,12,tzinfo=timezone.utc)
        self.locks={}
    def add(self, engine, mid, line, hours=2):
        p={k: 80 if float(k)<=line else 40 for k in LINES}
        return lock(self.locks,engine,mid,(self.now+timedelta(hours=hours)).isoformat(),p,self.now)
    def test_independent_lines(self):
        self.add('A','same',2.5); self.add('B','same',3.5); self.add('C','same',2.5)
        s=snapshot({},self.locks,self.now)['lists']
        self.assertEqual([r['id'] for r in s['YILDIZ']['2.5']],['same'])
        self.assertEqual([r['id'] for r in s['YILDIZ']['3.5']],['same'])
        self.assertEqual(s['FIRSAT'],[])
    def test_limit_and_no_escape(self):
        for i in range(25): self.add('A',str(i),6.5)
        self.add('B','risk',1.5); self.add('C','late',2.5,169)
        stars=snapshot({},self.locks,self.now)['lists']['YILDIZ']
        self.assertEqual(len(stars['6.5']),20)
        self.assertEqual(set(stars),set(LINES[1:]))
        self.assertEqual(stars['2.5'],[])
    def test_frozen(self):
        self.add('A','a',2.5); archive={}; first=snapshot(archive,self.locks,self.now)
        self.add('B','b',3.5)
        self.assertEqual(snapshot(archive,self.locks,self.now),first)
        self.assertEqual(first['lists']['YILDIZ']['3.5'],[])
