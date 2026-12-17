import unittest
from v20_form_selection_research import aggregate,choose,LINES

def report(dev,test):
    return {'metrics':{p+'_strict':{l:dict(n=10,brier=v,qualified=5,correct=3) for l in LINES} for p,v in [('development',dev),('reused_holdout',test)]}}
class FormSelectionTests(unittest.TestCase):
    def test_no_holdout_selection(self): self.assertEqual(choose({30:report(.1,.9),60:report(.2,.01)}),30)
    def test_missing_development(self):
        with self.assertRaises(ValueError): choose({30:{'metrics':{}}})
    def test_aggregate(self): self.assertEqual(aggregate(report(.2,.1),'development','2.5')['correct'],3)
    def test_tie(self): self.assertEqual(choose({60:report(.1,.2),30:report(.1,.3)}),30)
