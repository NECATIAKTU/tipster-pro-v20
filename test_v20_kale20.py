import unittest
from datetime import datetime,timedelta,timezone
from copy import deepcopy
from v20_lists import snapshot
from v20_kabul import lock,LINES

class Kale20(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,14,10,tzinfo=timezone.utc)
        self.locks={}
    def add(self,mid,hours=130,line=2.5,p=80,engine='A'):
        lock(self.locks,engine,mid,(self.now+timedelta(hours=hours)).isoformat(),{k:p if float(k)<=line else 40 for k in LINES},self.now)
    def kale(self,archive=None,now=None):
        return snapshot({} if archive is None else archive,self.locks,now or self.now)['lists']['KALE20']
    def test_weekend_only(self):
        for mid,h in [('fri',109),('sat',110),('sun',157),('mon',158)]: self.add(mid,h)
        self.assertEqual({r['id'] for r in self.kale()['items']},{'sat','sun'})
    def test_capacity_unique(self):
        for i in range(22): self.add(str(i))
        self.add('0',engine='B'); k=self.kale()
        self.assertEqual(k['candidate_count'],22);self.assertEqual(len(k['items']),20);self.assertTrue(k['complete'])
    def test_no_escape_and_shortfall(self):
        self.add('risk',line=1.5);self.add('ok');self.add('bad');self.locks['A|bad']['choice']='3.5 UST'
        k=self.kale();self.assertEqual([r['id'] for r in k['items']],['ok']);self.assertFalse(k['complete'])
    def test_priority(self):
        self.add('low',p=95);self.add('high',line=3.5,p=65)
        self.assertEqual(self.kale()['items'][0]['id'],'high')
    def test_freeze(self):
        self.add('a'); archive={}; first=self.kale(archive); saved=deepcopy(first)
        self.add('b'); first['items'].clear(); self.assertEqual(self.kale(archive,self.now+timedelta(days=1)),saved)
    def test_sunday_same_weekend(self):
        self.add('sun',hours=156);k=self.kale(now=self.now+timedelta(days=6))
        self.assertEqual(k['weekend_start'],'2026-12-19');self.assertEqual(len(k['items']),1)
    def test_legacy_unchanged(self):
        archive={'2026-12-14':{'lists':{}}}; old=deepcopy(archive)
        self.assertEqual(snapshot(archive,self.locks,self.now),old['2026-12-14']); self.assertEqual(archive,old)
    def test_expired_and_order(self):
        self.add('expired',hours=112);self.add('b',hours=140);self.add('a',hours=140)
        now=self.now+timedelta(hours=112); old=deepcopy(self.locks); first=self.kale(now=now)
        self.assertEqual([r['id'] for r in first['items']],['a','b']); self.assertEqual(old,self.locks)
        self.locks=dict(reversed(list(self.locks.items())));self.assertEqual(first,self.kale(now=now))
