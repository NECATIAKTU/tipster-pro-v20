import unittest
from datetime import date, timedelta
from v20_xg_opponent import opponent_adjusted

class OpponentTests(unittest.TestCase):
    def rows(self):
        rows=[]
        for i in range(12):
            d=date(2026,1,1)+timedelta(days=i)
            rows.extend([dict(match_id=str(i),date=d,team_id='A',venue='home',xg=2,xga=1),dict(match_id=str(i),date=d,team_id='B',venue='away',xg=1,xga=2)])
        return rows
    def test_neutral(self):
        r=opponent_adjusted(self.rows(),'A',date(2026,1,20),5,3)
        self.assertEqual((r['xg'],r['xga'],r['matches']),(2,1,5))
        self.assertFalse(r['promotion_allowed'])
    def test_future_excluded(self):
        rows=self.rows(); cutoff=date(2026,1,9)
        self.assertEqual(opponent_adjusted(rows,'A',cutoff,5,3),opponent_adjusted([r for r in rows if r['date']<cutoff],'A',cutoff,5,3))
    def test_missing(self):
        self.assertIsNone(opponent_adjusted(self.rows()[:2],'A',date(2026,1,20),5,3)['xg'])
    def test_invalid(self):
        with self.assertRaises(ValueError): opponent_adjusted([], 'A',date(2026,1,20),0,3)
