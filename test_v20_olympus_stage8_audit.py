import unittest
from v20_olympus_stage8_audit import audit, vector
from olympus_lab.config import GOAL_LINES

def p(v): return {'probabilities':{str(k):v for k in GOAL_LINES}}
class AuditTests(unittest.TestCase):
    def test_partial(self):
        r=audit([{'match_id':'a','engines':{'ZEUS X':p(.8),'ATHENA X':p(.7)}}]); q=r['pairs'][0]
        self.assertEqual(q['matches'],1); self.assertAlmostEqual(q['mean_absolute_difference_pp']['2.5'],10)
        self.assertEqual(r['pairs'][1]['matches'],0)
    def test_duplicate(self):
        row={'match_id':'a','engines':{}}; r=audit([row,row,None]); self.assertEqual((r['unique_matches'],r['duplicate_rows'],r['invalid_rows']),(1,1,1))
    def test_bad(self):
        for v in (True,float('nan'),float('inf'),-1,2,'0.8'): self.assertIsNone(vector(p(v)))
    def test_role(self):
        r=audit([]); self.assertEqual(r['engine_roles']['CHAOS X'],'ensemble'); self.assertFalse(r['production_gate']); self.assertEqual(len(r['pairs']),15)
