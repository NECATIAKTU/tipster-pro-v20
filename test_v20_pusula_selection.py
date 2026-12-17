import unittest
from v20_pusula_selection import select
class SelectionTests(unittest.TestCase):
    def test_no_escape(self): self.assertEqual(select(dict(probabilities=[.99,.64,.4,.3,.2,.1],experimental_score=[2,1]))['choice'],'RISKLI')
    def test_conflict_no_downgrade(self): self.assertEqual(select(dict(probabilities=[.99,.9,.8,.7,.2,.1],experimental_score=[2,1]))['reason'],'eligible')
    def test_high_line(self): self.assertEqual(select(dict(probabilities=[.99,.9,.8,.7,.65,.1],experimental_score=[4,2]))['choice'],'5.5 UST')
    def test_invalid(self):
        with self.assertRaises(ValueError): select(dict(probabilities=[.5,.9,.8,.7,.65,.1],experimental_score=[4,2]))
    def test_missing(self): self.assertEqual(select(None)['reason'],'insufficient_data')
    def test_unchanged_score(self):
        r=dict(probabilities=[.99,.9,.8,.7,.2,.1],experimental_score=[2,1]); self.assertIsNone(select(r)['score']); self.assertFalse(select(r)['production'])
