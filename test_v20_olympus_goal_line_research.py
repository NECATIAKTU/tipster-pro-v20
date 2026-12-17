import unittest
from v20_olympus_goal_line_research import compare
class GoalResearchTest(unittest.TestCase):
    def row(self, **kwargs):
        r=dict(engine='ZEUS X',match_id='a',locked_at='2026-12-10T10:00:00+00:00',kickoff='2026-12-11T10:00:00+00:00',status='TAMAMLANDI',actual_score=[2,1],probabilities=dict(zip(('1.5','2.5','3.5','4.5','5.5','6.5'),(.95,.8,.7,.5,.2,.1))))
        r.update(kwargs); return r
    def test_paired_choices(self):
        p=compare([self.row()])['engines']['ZEUS X']['policies']
        self.assertEqual(p['MAX_PROBABILITY']['correct'],1)
        self.assertEqual(p['HIGHEST_QUALIFIED']['wrong'],1)
        self.assertEqual(p['HIGHEST_QUALIFIED']['line_3.5'],1)
    def test_pending(self):
        p=compare([self.row(status='BEKLIYOR')])['engines']['ZEUS X']['policies']
        self.assertNotIn('evaluated',p['MAX_PROBABILITY'])
    def test_duplicate(self):
        self.assertEqual(compare([self.row(),self.row()])['engines']['ZEUS X']['coverage'],{'duplicate':1})
    def test_no_escape(self):
        r=self.row(); r['probabilities']['2.5']=.64; r['probabilities']['3.5']=.60
        self.assertEqual(compare([r])['engines']['ZEUS X']['coverage']['no_qualified_line'],1)
    def test_future_lock(self):
        self.assertEqual(compare([self.row(locked_at='2026-12-12T10:00:00+00:00')])['engines']['ZEUS X']['coverage']['invalid'],1)
    def test_invalid_threshold(self):
        with self.assertRaises(ValueError): compare([],True)
