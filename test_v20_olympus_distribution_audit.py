import unittest
from v20_olympus_distribution_audit import inspect_prediction, audit_distributions
from olympus_lab.config import GOAL_LINES

def row():
    return {'engine':'ZEUS X','match_id':'a','distribution':[[0,0,.4],[2,1,.6]],'probabilities':{str(k):.6 if k<3 else 0 for k in GOAL_LINES},'score':[2,1],'score_probability':.6}

class TestDistributionAudit(unittest.TestCase):
    def test_valid(self): self.assertEqual(inspect_prediction(row()),[])
    def test_duplicate(self):
        r=row();r['distribution'].append([0,0,0]);self.assertEqual(inspect_prediction(r),['duplicate_score_cell'])
    def test_mass(self):
        r=row();r['distribution'][0][2]=.3;self.assertIn('distribution_mass',inspect_prediction(r))
    def test_goals(self):
        r=row();r['probabilities']['2.5']=.5;self.assertIn('goal_probability_mismatch',inspect_prediction(r))
    def test_score(self):
        r=row();r['score_probability']=.5;self.assertIn('score_probability_mismatch',inspect_prediction(r))
    def test_invalid(self):
        r=row();r['distribution'][0][2]=True;self.assertEqual(inspect_prediction(r),['invalid_cell'])
    def test_aggregate(self):
        r=audit_distributions([row(),row(),None]);self.assertEqual(r['duplicate_records'],1);self.assertEqual(r['invalid_records'],1);self.assertEqual(r['engines']['ZEUS X']['consistent'],1);self.assertFalse(r['production_gate'])
