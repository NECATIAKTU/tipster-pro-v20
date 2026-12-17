import unittest
from datetime import datetime, timezone
from v20_lists import performance

class ScoreGuard(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,15,12,tzinfo=timezone.utc)
        self.row=dict(engine='A',id='1',kickoff=self.now.isoformat(),state='DOGRU',choice='2.5 UST',actual=[2,1])
    def test_invalid_scores(self):
        for score in (None,[True,2],[-1,5],[3],['2',1],[0,0]):
            with self.subTest(score=score):
                self.assertEqual(performance([dict(self.row,actual=score)],self.now)['GUN'],{})
    def test_invalid_line(self):
        for line in ('1.5 UST','9.5 UST',None):
            self.assertEqual(performance([dict(self.row,choice=line)],self.now)['GUN'],{})
    def test_false_loss(self):
        self.assertEqual(performance([dict(self.row,state='YANLIS')],self.now)['GUN'],{})
    def test_valid_loss(self):
        self.assertEqual(performance([dict(self.row,state='YANLIS',actual=[1,1])],self.now)['GUN']['A']['YANLIS'],1)
    def test_conflict_isolated(self):
        rows=[self.row,dict(self.row,actual=[0,0]),dict(self.row,id='2')]
        self.assertEqual(performance(rows,self.now)['GUN']['A']['DOGRU'],1)
    def test_tuple_duplicate(self):
        self.assertEqual(performance([self.row,dict(self.row,actual=(2,1))],self.now)['GUN']['A']['DOGRU'],1)
