import unittest
from datetime import datetime, timezone, timedelta
from v20_lists import snapshot
from v20_kabul import lock, LINES

class Top5Daily(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,14,22,tzinfo=timezone.utc)
        self.locks={}
    def add(self,engine,mid,hours,line):
        p={k:80 if float(k)<=line else 40 for k in LINES}
        lock(self.locks,engine,mid,(self.now+timedelta(hours=hours)).isoformat(),p,self.now)
    def test_filter_before_dedup(self):
        self.add('A','same',3,4.5); self.add('B','same',1,2.5)
        top=snapshot({},self.locks,self.now)['lists']['TOP5']
        self.assertEqual([r['engine'] for r in top['items']],['B'])
        self.assertEqual(top['candidate_count'],1)
    def test_utc_date_and_freeze(self):
        self.add('A','today',1,3.5); self.add('B','tomorrow',3,4.5)
        archive={}
        first=snapshot(archive,self.locks,self.now.astimezone(timezone(timedelta(hours=3))))
        self.assertEqual([r['id'] for r in first['lists']['TOP5']['items']],['today'])
        self.assertEqual(snapshot(archive,self.locks,self.now),first)
        self.assertIn('2026-12-14',archive)
    def test_cap(self):
        for i in range(8): self.add('A',str(i),1,2.5)
        top=snapshot({},self.locks,self.now)['lists']['TOP5']
        self.assertEqual(len(top['items']),5); self.assertEqual(top['candidate_count'],8)
        self.assertTrue(top['complete'])
    def test_naive_rejected(self):
        with self.assertRaises(ValueError): snapshot({}, {}, self.now.replace(tzinfo=None))
