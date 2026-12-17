import unittest
from olympus_lab.math_core import build_prediction,independent_poisson
from v20_olympus_score_challenger import candidates,audit

class ScoreChallengerTests(unittest.TestCase):
    def row(self):
        p=build_prediction('ZEUS X',independent_poisson(1.7,1.6))
        p['distribution']=[[h,a,v] for (h,a),v in p['distribution'].items()]
        return dict(p,match_id='m',locked_at='2026-01-01T00:00:00Z',kickoff='2026-01-02T00:00:00Z',status='TAMAMLANDI',actual_score=[1,2])
    def test_total_mode(self):
        r=self.row(); c=candidates(r)
        self.assertEqual(c['joint_mode'],(1,1)); self.assertEqual(sum(c['total_mode']),3); self.assertEqual(r['score'],(1,1))
    def test_duplicate(self):
        r=self.row(); self.assertEqual(audit([r,r])['excluded']['duplicate'],1)
    def test_late_lock(self):
        r=self.row(); r['locked_at']=r['kickoff']; self.assertEqual(audit([r])['excluded']['invalid_lock'],1)
    def test_invalid_distribution(self):
        r=self.row(); r['distribution']=[]; self.assertEqual(audit([r])['excluded']['invalid_distribution'],1)
    def test_metrics(self):
        r=self.row(); m=audit([r])['engines']['ZEUS X']; self.assertEqual(m['locked']['settled'],1); self.assertEqual(m['locked']['total_absolute_error'],1); self.assertEqual(m['total_mode']['total_absolute_error'],0)
