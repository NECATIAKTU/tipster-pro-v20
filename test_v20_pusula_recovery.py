import unittest
from v20_pusula_recovery import recover
from v20_pusula_selection import select
class RecoveryTests(unittest.TestCase):
    def test_score_veto(self):
        b=dict(probabilities=[.9,.7,.3,.2,.1,.01],experimental_score=[1,1]); d=select(b); r=recover(b,None,d)
        self.assertEqual(r['status'],'eligible'); self.assertFalse(r['locked']); self.assertEqual(d['choice'],'2.5 UST'); self.assertTrue(r['lines'][0]['score_conflict'])
    def test_low_preserved(self):
        b=dict(probabilities=[.8,.5,.3,.2,.1,.01],experimental_score=[1,1]); r=recover(b,None,select(b))
        self.assertEqual(r['status'],'low_probability_archive'); self.assertEqual(len(r['lines']),5)
    def test_alternative(self):
        b=dict(probabilities=[.8,.5,.3,.2,.1,.01],experimental_score=[1,1]); a=dict(probabilities=[.9,.7,.4,.3,.2,.1]); r=recover(b,a,select(b)); self.assertEqual(r['status'],'alternative_review'); self.assertFalse(r['publish'])
    def test_missing(self):
        self.assertEqual(recover(None,None,select(None))['status'],'missing_data')
