import unittest
from datetime import datetime, timedelta, timezone
from v20_lists import settle, performance

class SettlementGuard(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,15,0,30,tzinfo=timezone.utc)
        self.row=dict(engine='A',id='1',choice='2.5 UST',kickoff=(self.now-timedelta(minutes=20)).isoformat(),locked_at=(self.now-timedelta(hours=1)).isoformat())
        self.result={'1':dict(status='FINISHED',verified_at=self.now.isoformat(),score=[2,1])}
    def test_invalid_choices(self):
        for choice in ('1.5 UST','9.5 UST','invalid',None):
            self.assertEqual(settle({'a':dict(self.row,choice=choice)},self.result,self.now)[0]['state'],'RISKLI')
    def test_locked_choice_not_recomputed(self):
        self.assertEqual(settle({'a':self.row},self.result,self.now)[0]['state'],'DOGRU')
    def test_utc_performance(self):
        rows=settle({'a':self.row},self.result,self.now)
        self.assertEqual(performance(rows,self.now),performance(rows,self.now.astimezone(timezone(timedelta(hours=-5)))))
    def test_naive_rejected(self):
        with self.assertRaises(ValueError): performance([],self.now.replace(tzinfo=None))
