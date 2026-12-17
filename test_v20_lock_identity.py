import unittest
from datetime import datetime, timezone, timedelta
from v20_kabul import lock, LINES

class LockIdentityTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,15,tzinfo=timezone.utc)
        self.k=(self.now+timedelta(hours=2)).isoformat()
        self.p=dict(zip(LINES,[90,80,70,40,20,10]))
    def test_delimiter_collision(self):
        for e,m in [('A|B','C'),('A','B|C'),('', 'C')]:
            with self.assertRaises(ValueError): lock({},e,m,self.k,self.p,self.now)
    def test_reschedule_preserves_original(self):
        a={}; r=lock(a,'A','1',self.k,self.p,self.now)
        with self.assertRaises(ValueError): lock(a,'A','1',(self.now+timedelta(hours=3)).isoformat(),self.p,self.now)
        self.assertEqual(a,{'A|1':r})
    def test_equivalent_timezone(self):
        a={}; r=lock(a,'A','1',self.k,self.p,self.now)
        self.assertEqual(r,lock(a,'A','1','2026-12-15T03:00:00+01:00',{},self.now))
    def test_naive_time(self):
        with self.assertRaises(ValueError): lock({},'A','1',self.k,self.p,self.now.replace(tzinfo=None))
