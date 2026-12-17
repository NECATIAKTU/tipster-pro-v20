import unittest
from datetime import date
from v20_goal_reliability_audit import Audit
class AuditTests(unittest.TestCase):
    def test_invalid(self):
        for ps in ([.2,.8,.1,.1,.1,.1],[float('nan')]*6,[1.1]*6,[.5]):
            with self.assertRaises(ValueError): Audit().observe(date(2026,1,1),'x','m',ps,3)
    def test_qualified_and_line(self):
        a=Audit(); a.observe(date(2026,1,1),'x','m',[.9,.7,.6,.4,.2,.1],3)
        rows=[r for r in a.report() if r['league']=='ALL' and r['band']=='qualified']
        self.assertEqual(len(rows),2); self.assertTrue(all(r['correct']==1 and r['small_sample'] for r in rows))
    def test_wilson(self):
        a=Audit(); a.observe(date(2026,1,1),'x','m',[1]*6,0)
        self.assertTrue(all(0<=r['wilson95'][0]<=r['wilson95'][1]<=1 for r in a.report()))
