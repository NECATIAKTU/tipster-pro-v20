import unittest
from unittest.mock import patch
from v20_pusula_opportunities import classify
from v20_pusula_recovery import recover
from v20_pusula_decision_review import review as decision_review
from v20_pusula_identity_review import compare
from v20_pusula_review import review

class GoalOnly(unittest.TestCase):
    def test_missing_score(self):
        p={'probabilities':[.9,.8,.66,.4,.2,.1]}
        d=classify(p)
        self.assertEqual(d['choice'],'3.5 UST')
        self.assertIsNone(d['review_lines'][0]['score_agrees'])
        self.assertEqual(recover(p,None,d)['status'],'eligible')
        self.assertIsNone(decision_review(p)['modal_score'])
        self.assertEqual(compare(p,None)['status'],'eligible')
        with patch('v20_pusula_review.predict',return_value=p):
            self.assertEqual(review({'lig':'x','tarih':'2026-12-01T12:00:00Z'},[],180)['decision']['choice'],'3.5 UST')
    def test_score_cannot_veto(self):
        for score in ([0,0],[5,5],None):
            p={'probabilities':[.9,.8,.66,.4,.2,.1],'experimental_score':score}
            self.assertEqual(classify(p)['choice'],'3.5 UST')
            self.assertFalse(compare(p,None)['locked'])
