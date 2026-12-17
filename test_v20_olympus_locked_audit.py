import unittest
from olympus_lab.config import ENGINES, GOAL_LINES
from v20_olympus_locked_audit import audit_locked


def rows():
    return [dict(engine=e, match_id='m', status='TAMAMLANDI', locked_at='2026-01-01T10:00:00+00:00', kickoff='2026-01-01T11:00:00+00:00', actual_score=[2,1], probabilities={str(k): .5 for k in GOAL_LINES}) for e in ENGINES]

class LockedAuditTest(unittest.TestCase):
    def test_common(self):
        a = audit_locked(rows()); self.assertEqual(a['common_matches'],1); self.assertEqual(a['brier_by_engine'][ENGINES[0]]['2.5'],.25); self.assertFalse(a['production_gate'])
    def test_late(self):
        r=rows(); r[0]['locked_at']=r[0]['kickoff']; self.assertEqual(audit_locked(r)['common_matches'],0)
    def test_conflict(self):
        r=rows(); r[0]['actual_score']=[1,0]; self.assertEqual(audit_locked(r)['excluded']['conflicting_result_or_kickoff'],1)
    def test_duplicate(self):
        r=rows(); self.assertEqual(audit_locked(r+[r[0]])['common_matches'],0)
    def test_empty(self):
        self.assertIsNone(audit_locked([])['brier_by_engine'][ENGINES[0]]['2.5'])
    def test_pending(self):
        r=rows(); r[0]['status']='BEKLIYOR'; self.assertEqual(audit_locked(r)['common_matches'],0)

    def test_exact_score_metrics(self):
        r = rows()
        for row in r: row['score'] = [2, 1]
        r[1]['score'] = [1, 1]
        a = audit_locked(r)['score_metrics_by_engine']
        self.assertEqual(a[ENGINES[0]]['correct'], 1)
        self.assertEqual(a[ENGINES[1]]['incorrect'], 1)
        self.assertEqual(a[ENGINES[1]]['total_goals_mae'], 1)

    def test_invalid_score_does_not_block_goal_evaluation(self):
        r = rows(); r[0]['score'] = [True, 1]
        a = audit_locked(r)
        self.assertEqual(a['common_matches'], 1)
        self.assertEqual(a['score_metrics_by_engine'][ENGINES[0]]['missing_or_invalid'], 1)
        self.assertIsNone(a['score_metrics_by_engine'][ENGINES[0]]['accuracy'])

    def test_empty_score_metrics(self):
        a = audit_locked([])['score_metrics_by_engine'][ENGINES[0]]
        self.assertEqual(a['evaluated'], 0)
        self.assertIsNone(a['total_goals_mae'])
