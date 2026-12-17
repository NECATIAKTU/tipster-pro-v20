import unittest
from datetime import datetime,timedelta,timezone
from copy import deepcopy
from v20_lists import snapshot
from v20_kabul import lock,LINES

class Paket12(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,14,10,tzinfo=timezone.utc)
        self.locks={}
    def add(self,mid,h=12,line=2.5,p=80,engine='A'):
        lock(self.locks,engine,mid,(self.now+timedelta(hours=h)).isoformat(),{k:p if float(k)<=line else 40 for k in LINES},self.now)
    def package(self,archive=None,now=None):
        return snapshot({} if archive is None else archive,self.locks,now or self.now)['lists']['PAKET12']
    def test_window(self):
        for mid,h in [('a',1),('b',168),('c',169)]: self.add(mid,h)
        self.assertEqual({r['id'] for r in self.package()['items']},{'a','b'})
    def test_unique_capacity(self):
        for i in range(14): self.add(str(i))
        self.add('0',engine='B'); p=self.package()
        self.assertEqual((len(p['items']),p['candidate_count'],p['missing_count'],p['complete']),(12,14,0,True))
    def test_shortfall(self):
        self.add('a'); self.add('risk',line=1.5); p=self.package()
        self.assertEqual((len(p['items']),p['missing_count'],p['complete']),(1,11,False))
    def test_priority(self):
        self.add('a',p=95);self.add('b',line=3.5,p=65)
        self.assertEqual(self.package()['items'][0]['id'],'b')
    def test_archive(self):
        self.add('a'); archive={}; p=self.package(archive); saved=deepcopy(p);p['items'].clear();self.add('b')
        self.assertEqual(self.package(archive,self.now+timedelta(hours=1)),saved)
        self.assertNotEqual(self.package(archive,self.now+timedelta(days=1))['coupon_id'],saved['coupon_id'])
    def test_metadata(self):
        p=self.package();self.assertEqual(p['window_end'],(self.now+timedelta(hours=168)).isoformat());self.assertEqual(p['coupon_id'],'PAKET12:2026-12-14')
    def test_old_archive(self):
        archive={'2026-12-14':{'lists':{}}}; saved=deepcopy(archive);snapshot(archive,self.locks,self.now);self.assertEqual(archive,saved)
    def test_locks_unchanged(self):
        self.add('a');saved=deepcopy(self.locks);self.package();self.assertEqual(self.locks,saved)
