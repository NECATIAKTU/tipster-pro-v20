import unittest
from v20_pusula_tail_audit import summarize
class TailAudit(unittest.TestCase):
    def test_empty(self):
        self.assertIsNone(summarize([])['lines']['6.5']['brier'])
    def test_no_eligible(self):
        r=summarize([([.9,.64,.3,.2,.1,.01],(2,1),4)])
        self.assertEqual(r['reasons'],{'no_eligible_line':1})
        self.assertIsNone(r['lines']['3.5']['selected_hit_rate'])
    def test_conflict(self):
        r=summarize([([.9,.8,.7,.1,.05,.01],(1,1),4)])
        self.assertEqual(r['reasons'],{'eligible':1})
        self.assertEqual(r['lines']['3.5']['eligible_hits'],1)
        self.assertEqual(r['lines']['3.5']['selected'],1)
    def test_selected(self):
        r=summarize([([.9,.8,.7,.1,.05,.01],(2,2),2)])
        self.assertEqual(r['lines']['3.5']['selected_hit_rate'],0)
        self.assertFalse(r['calibration_approved'])
