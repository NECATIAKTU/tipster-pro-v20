import unittest
from datetime import datetime, timedelta, timezone
from v20_lists import snapshot
from v20_kabul import lock, LINES

class Top20Weekly(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,14,10,tzinfo=timezone.utc)
        self.locks={}
    def add(self,mid,kickoff,engine='A'):
        lock(self.locks,engine,mid,kickoff.isoformat(),{k:80 if float(k)<=2.5 else 40 for k in LINES},self.now)
    def test_actual_utc_order(self):
        self.add('early',(self.now+timedelta(hours=1)).astimezone(timezone(timedelta(hours=5))))
        self.add('late',self.now+timedelta(hours=2))
        self.assertEqual([r['id'] for r in snapshot({},self.locks,self.now)['lists']['TOP20']['items']],['early','late'])
    def test_week_boundary(self):
        self.add('sunday',self.now+timedelta(days=6,hours=13))
        self.add('next_monday',self.now+timedelta(days=6,hours=14))
        self.assertEqual([r['id'] for r in snapshot({},self.locks,self.now)['lists']['TOP20']['items']],['sunday'])
    def test_week_freeze_and_copy(self):
        self.add('first',self.now+timedelta(days=2)); archive={}
        first=snapshot(archive,self.locks,self.now)['lists']['TOP20']
        self.add('new',self.now+timedelta(days=3))
        later=snapshot(archive,self.locks,self.now+timedelta(days=1))['lists']['TOP20']
        self.assertEqual(first,later); later['items'].clear()
        self.assertEqual(archive['WEEK:2026-12-14'],first)
    def test_capacity_and_dedup(self):
        for i in range(22): self.add(str(i),self.now+timedelta(days=2))
        self.add('0',self.now+timedelta(days=2),'B')
        top=snapshot({},self.locks,self.now)['lists']['TOP20']
        self.assertEqual(top['candidate_count'],22); self.assertEqual(len(top['items']),20); self.assertTrue(top['complete'])
