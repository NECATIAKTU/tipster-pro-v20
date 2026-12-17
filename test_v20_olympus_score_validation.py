import unittest
from test_v20_olympus_score_challenger import ScoreChallengerTests
from v20_olympus_score_validation import evaluate
from olympus_lab.config import ENGINES

class ValidationTests(unittest.TestCase):
    def rows(self):
        return [dict(ScoreChallengerTests().row(),engine=e,settled_at='2026-01-03T00:00:00Z') for e in ENGINES]
    def test_common(self):
        r=evaluate(self.rows()); self.assertEqual(r['common_matches'],1); self.assertIn('total_median',r['engines']['ZEUS X'])
    def test_early(self):
        rs=self.rows(); rs[0]['settled_at']=rs[0]['kickoff']; self.assertEqual(evaluate(rs)['common_matches'],0)
    def test_conflict(self):
        rs=self.rows(); rs[0]['actual_score']=[2,2]; self.assertEqual(evaluate(rs)['common_matches'],0)
    def test_duplicate(self):
        rs=self.rows(); self.assertEqual(evaluate(rs+[rs[0]])['common_matches'],0)
