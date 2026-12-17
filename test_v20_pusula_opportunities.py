import unittest
from v20_pusula_opportunities import classify,summarize
class Opportunities(unittest.TestCase):
    def test_rejected_kept(self):
        r=classify({'probabilities':[.9,.64,.5,.3,.2,.1],'experimental_score':[2,1]})
        self.assertEqual(r['choice'],'RISKLI'); self.assertEqual(len(r['review_lines']),5); self.assertFalse(r['production'])
    def test_score_conflict(self):
        r=classify({'probabilities':[.9,.7,.66,.3,.2,.1],'experimental_score':[2,1]})
        self.assertEqual(r['reason'],'eligible'); self.assertTrue(r['review_lines'][0]['score_agrees']); self.assertFalse(r['review_lines'][1]['score_agrees'])
    def test_observed_not_used_in_decision(self):
        f={'lig':'x','tarih':'2026-01-01','ev':'a','dep':'b','ev_gol':3,'dep_gol':1}; p={'probabilities':[.9,.64,.5,.3,.2,.1],'experimental_score':[2,1]}
        s=summarize([(f,p)]); self.assertEqual(s['rejected_realized_by_line']['2.5'],1); self.assertEqual(s['buckets']['2.5']['60-65'],{'n':1,'hits':1}); self.assertFalse(s['production'])
    def test_no_data(self):
        self.assertEqual(classify(None)['review_lines'],[])
