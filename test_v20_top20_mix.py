import unittest
from datetime import datetime,timedelta,timezone
from copy import deepcopy
from v20_lists import snapshot
from v20_kabul import lock,LINES

class Top20Mix(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,14,10,tzinfo=timezone.utc)
        self.locks={}
    def add(self,mid,line=2.5,p=80,engine='A',hours=2):
        lock(self.locks,engine,mid,(self.now+timedelta(hours=hours)).isoformat(),{k:p if float(k)<=line else 40 for k in LINES},self.now)
    def mix(self,archive=None,now=None):
        return snapshot({} if archive is None else archive,self.locks,now or self.now)['lists']['TOP20_MIX']
    def test_weighted_distinct_from_top20(self):
        self.add('high',3.5,65); self.add('strong',2.5,95)
        s=snapshot({},self.locks,self.now)['lists']
        self.assertEqual(s['TOP20']['items'][0]['id'],'high')
        self.assertEqual(s['TOP20_MIX']['items'][0]['id'],'strong')
    def test_capacity_and_duplicate(self):
        for i in range(22): self.add(str(i))
        self.add('0',engine='B')
        m=self.mix(); self.assertEqual(m['candidate_count'],22); self.assertEqual(len(m['items']),20); self.assertTrue(m['complete'])
    def test_no_escape_and_bad_lock(self):
        self.add('risk',1.5); self.add('valid'); self.add('bad')
        self.locks['A|bad']['choice']='3.5 UST'
        self.assertEqual([r['id'] for r in self.mix()['items']],['valid'])
        self.assertFalse(self.mix()['complete'])
    def test_boundary_and_expiry(self):
        self.add('sun',hours=157); self.add('mon',hours=158); self.add('expired',hours=1)
        self.assertEqual([r['id'] for r in self.mix(now=self.now+timedelta(hours=1))['items']],['sun'])
    def test_freeze_and_copy(self):
        self.add('first',hours=50); archive={}; first=self.mix(archive); saved=deepcopy(first)
        self.add('new',hours=60); first['items'].clear()
        self.assertEqual(self.mix(archive,self.now+timedelta(days=1)),saved)
        self.assertEqual(archive['MIX:WEEK:2026-12-14'],saved)
    def test_legacy_archive_unchanged(self):
        archive={'2026-12-14':{'lists':{'TOP20':{'items':[]}}}}
        old=deepcopy(archive); self.assertEqual(snapshot(archive,self.locks,self.now),old['2026-12-14']); self.assertEqual(archive,old)
    def test_input_order_and_lock_integrity(self):
        self.add('b'); self.add('a'); original=deepcopy(self.locks); first=self.mix()
        self.locks=dict(reversed(list(self.locks.items())))
        self.assertEqual(first,self.mix()); self.assertEqual(self.locks,original)
