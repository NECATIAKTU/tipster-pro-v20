import unittest
from datetime import datetime, timedelta, timezone
from v20_lists import snapshot
from v20_kabul import lock, LINES

class Top10Daily(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,14,10,tzinfo=timezone.utc)
        self.locks={}
        for i in range(12):
            lock(self.locks,'A',str(i),(self.now+timedelta(hours=3)).isoformat(),{k:80 if float(k)<=2.5 else 40 for k in LINES},self.now)
    def test_capacity(self):
        top=snapshot({},self.locks,self.now)['lists']['TOP10']
        self.assertEqual(len(top['items']),10)
        self.assertEqual(top['candidate_count'],12)
        self.assertTrue(top['complete'])
    def test_first_return_cannot_modify_archive(self):
        archive={}
        first=snapshot(archive,self.locks,self.now)
        first['lists']['TOP10']['items'][0]['probabilities']['2.5']=0
        first['lists']['TOP10']['items'].clear()
        self.assertEqual(len(archive['2026-12-14']['lists']['TOP10']['items']),10)
        self.assertEqual(archive['2026-12-14']['lists']['TOP10']['items'][0]['probabilities']['2.5'],80)
    def test_repeat_return_cannot_modify_archive(self):
        archive={}
        snapshot(archive,self.locks,self.now)
        repeat=snapshot(archive,{},self.now+timedelta(hours=1))
        repeat['lists']['TOP10']['items'].pop()
        self.assertEqual(len(snapshot(archive,{},self.now)['lists']['TOP10']['items']),10)
    def test_incomplete_not_filled(self):
        top=snapshot({},dict(list(self.locks.items())[:3]),self.now)['lists']['TOP10']
        self.assertEqual(len(top['items']),3)
        self.assertFalse(top['complete'])
