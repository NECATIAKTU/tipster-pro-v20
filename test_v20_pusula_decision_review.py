import unittest
from v20_pusula_decision_review import review, compare
class DecisionReviewTests(unittest.TestCase):
    def test_conflict_review(self):
        x=review(dict(probabilities=[.95,.8,.7,.66,.1,.01],experimental_score=[1,0])); self.assertEqual(x['strict']['choice'],'4.5 UST'); self.assertEqual(x['candidate']['line'],4.5); self.assertTrue(x['score_warning']); self.assertEqual(x['modal_score'],[1,0]); self.assertFalse(x['publish']); self.assertFalse(x['locked'])
    def test_no_escape(self):
        self.assertIsNone(review(dict(probabilities=[.99,.64,.4,.3,.2,.1],experimental_score=[2,1]))['candidate'])
    def test_invalid(self):
        with self.assertRaises(ValueError): review(dict(probabilities=[.2,.9,.3,.2,.1,0],experimental_score=[2,1]))
    def test_missing(self): self.assertIsNone(review(None)['candidate'])
    def test_accounting(self):
        p=[.95,.8,.5,.3,.2,.1]; r=compare([('eng.1',p,[1,0],3),('eng.1',p,[1,0],2),('eng.1',p,[2,1],3)])['ALL']; self.assertEqual((r['strict_selected'],r['strict_hits'],r['recovered'],r['recovered_hits'],r['recovered_wrong']), (1,1,2,1,1))
