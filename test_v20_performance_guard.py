import unittest
from datetime import datetime, timezone, timedelta
from v20_lists import performance, settle
class PerformanceGuard(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,15,12,tzinfo=timezone.utc)
        self.row=dict(engine='A',id='1',kickoff=self.now.isoformat(),state='DOGRU',choice='2.5 UST',actual=[2,1])
    def test_duplicate(self):
        self.assertEqual(performance([self.row,self.row],self.now)['GUN']['A']['DOGRU'],1)
    def test_conflict(self):
        self.assertEqual(performance([self.row,dict(self.row,state='YANLIS')],self.now)['GUN'],{})
    def test_bad_rows(self):
        self.assertEqual(performance([None,{},dict(self.row,kickoff='bad'),dict(self.row,state='bad'),self.row],self.now)['GUN']['A']['DOGRU'],1)
    def test_engines_independent(self):
        self.assertEqual(len(performance([self.row,dict(self.row,engine='B')],self.now)['GUN']),2)
    def test_future_result(self):
        self.assertEqual(performance([dict(self.row,kickoff=(self.now+timedelta(hours=1)).isoformat())],self.now)['GUN'],{})
    def test_naive_settlement(self):
        with self.assertRaises(ValueError): settle({}, {}, self.now.replace(tzinfo=None))
