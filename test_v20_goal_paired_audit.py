import unittest
from datetime import date,timedelta
from v20_goal_paired_audit import PairedAudit, MODELS
class PairedTests(unittest.TestCase):
    def test_equal(self):
        a=PairedAudit('2026-01-01')
        for i in range(12):
            for m in MODELS: a.observe(date(2026,1,1)+timedelta(weeks=i),'x',m,[.5]*6,3)
        self.assertTrue(all(r['brier_delta']==0 and r['exploratory_interval95']==[0,0] and r['n']==12 for r in a.report(100)))
    def test_better(self):
        a=PairedAudit('2026-01-01')
        for m in MODELS: a.observe(date(2026,1,1),'x',m,[.5 if m==MODELS[0] else .9]*6,7)
        self.assertAlmostEqual(a.report()[0]['brier_delta'],-.24)
        self.assertIsNone(a.report()[0]['exploratory_interval95'])
    def test_unpaired(self):
        a=PairedAudit('2026-01-01')
        with self.assertRaises(ValueError): a.observe(date(2026,1,1),'x',MODELS[1],[.5]*6,3)
    def test_incomplete(self):
        a=PairedAudit('2026-01-01'); a.observe(date(2026,1,1),'x',MODELS[0],[.5]*6,3)
        with self.assertRaises(ValueError): a.report()
