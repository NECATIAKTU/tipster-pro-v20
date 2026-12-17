import unittest
from unittest.mock import patch
from v20_pusula_review import review

class ReviewTests(unittest.TestCase):
    def test_missing(self):
        with patch('v20_pusula_review.predict',return_value=None):
            r=review({},[],180)
        self.assertEqual(r['opportunities'],[]); self.assertFalse(r['publish'])
    def test_review_does_not_override_selection(self):
        p={'probabilities':[.9,.7,.62,.4,.2,.1],'experimental_score':[1,1]}
        q={'probabilities':[.9,.8,.7,.4,.2,.1]}
        with patch('v20_pusula_review.predict',return_value=p),patch('v20_pusula_review.rates',return_value=(2,2,0)),patch('v20_pusula_review.distribution',return_value=q):
            r=review({'tarih':'2026-12-01T12:00:00Z','lig':'x'},[],180)
        self.assertEqual(r['decision']['choice'],'2.5 UST'); self.assertFalse(r['locked']); self.assertEqual(len(r['opportunities']),2)
        self.assertIn('score_conflict',r['opportunities'][0]['reasons']); self.assertIn('alternative_model_signal',r['opportunities'][1]['reasons'])
