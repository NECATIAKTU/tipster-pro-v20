import unittest
from v20_football_txt import parse
class Test(unittest.TestCase):
 def p(self,s): return parse(s,'fin.1',[2025],'test')
 def test_valid(self):
  r=self.p('Sat Apr 5 2025\n15:00 A v B 3-2 (1-2)\n C v D 0-0'); self.assertEqual(len(r['records']),2); self.assertEqual(r['records'][0]['half_time'],[1,2]); self.assertEqual(r['records'][0]['precision'],'date')
 def test_unscored(self): self.assertEqual(self.p('Sat Apr 5\nA v B')['unscored'],1)
 def test_invalid_ht(self): self.assertFalse(self.p('Sat Apr 5\nA v B 1-0 (2-0)')['records'])
 def test_conflict(self): self.assertEqual(self.p('Sat Apr 5\nA v B 1-0\nA v B 2-0')['conflicts'],1)
 def test_duplicate(self): self.assertEqual(len(self.p('Sat Apr 5\nA v B 1-0\nA v B 1-0')['records']),1)
 def test_bad_date(self): self.assertFalse(self.p('Sun Apr 5\nA v B 1-0')['records'])
if __name__=='__main__': unittest.main()
