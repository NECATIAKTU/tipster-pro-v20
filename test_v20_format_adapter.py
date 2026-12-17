import unittest,json
from v20_format_adapter import parse,normalize
class Tests(unittest.TestCase):
 def setUp(self): self.r=dict(home='A',away='B',home_goals=2,away_goals=0,match_date='2026-01-01',league='x')
 def check(self,rows): return normalize(rows,'x','2026-12-16')
 def test_existing(self): self.assertEqual(self.check([self.r]),([self.r],[]))
 def test_strings(self): self.assertEqual(self.check([dict(self.r,home_goals='2')])[0],[self.r])
 def test_bad_row(self): self.assertEqual(len(self.check([dict(self.r,away_goals=None),self.r])[0]),1)
 def test_bool(self): self.assertFalse(self.check([dict(self.r,home_goals=True)])[0])
 def test_negative(self): self.assertFalse(self.check([dict(self.r,home_goals=-1)])[0])
 def test_conflict(self): self.assertFalse(self.check([dict(self.r,FTHG=3)])[0])
 def test_league(self): self.assertFalse(self.check([dict(self.r,league='y')])[0])
 def test_future(self): self.assertFalse(self.check([dict(self.r,match_date='2026-12-16')])[0])
 def test_csv(self): self.assertEqual(parse(b'Date,HomeTeam,AwayTeam,FTHG,FTAG\n2026-01-01,A,B,2,0\n2026-01-02,C,D,1\n','csv','x','2026-12-16')[0],[self.r])
 def test_json(self): self.assertEqual(parse(json.dumps([self.r]).encode(),'json','x','2026-12-16')[0],[self.r])
 def test_ambiguous_date(self): self.assertFalse(self.check([dict(self.r,match_date='01/02/26')])[0])
if __name__=='__main__': unittest.main()
