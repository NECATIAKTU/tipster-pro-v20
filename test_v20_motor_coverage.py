import unittest
from v20_motor_coverage import audit
class Coverage(unittest.TestCase):
 def test_missing(self):
  r=audit({'X':['kor']},{'X':['kor']},[],[]); self.assertEqual(r['rows'][0]['status'],'CATALOG_MISSING'); self.assertFalse(r['production'])
 def test_separate_banks(self):
  r=audit({'X':['irl']},{'X':['irl']},[{'kod':'irl.1','gecmis':0}], [{'lig':'irl.1'}]); self.assertEqual(r['rows'][0]['status'],'CENTRAL_HISTORY_MISSING'); self.assertFalse(r['rows'][0]['live_verified'])
 def test_drift(self):
  self.assertFalse(audit({'X':['a']},{'X':['b']},[],[])['assignment_consistent'])
 def test_both_missing(self):
  self.assertEqual(audit({'X':['a']},{},[{'kod':'a.1'}],[])['rows'][0]['status'],'BOTH_HISTORY_MISSING')
