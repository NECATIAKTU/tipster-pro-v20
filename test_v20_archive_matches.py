import unittest,json
from datetime import date
from v20_archive_matches import parse_json
class Test(unittest.TestCase):
 def run_rows(self,rows): return parse_json(json.dumps({'matches':rows}),'fin.1','fixture',date(2023,1,1),date(2025,12,31))
 def row(self,ft=[3,2],ht=[1,1]): return {'date':'2025-05-01','team1':'A','team2':'B','score':{'ft':ft,'ht':ht}}
 def test_halves(self): self.assertEqual(self.run_rows([self.row()])['records'][0]['second_half'],[2,1])
 def test_duplicate(self): self.assertEqual(len(self.run_rows([self.row(),self.row()])['records']),1)
 def test_conflict(self): self.assertEqual(self.run_rows([self.row(),self.row([4,2])])['records'],[])
 def test_invalid(self): self.assertEqual(self.run_rows([self.row([1,0],[2,0])])['rejected'],1)
 def test_unscored(self): self.assertEqual(self.run_rows([self.row(None)])['unscored'],1)
 def test_research_only(self): self.assertFalse(self.run_rows([self.row()])['records'][0]['production'])
if __name__=='__main__': unittest.main()
