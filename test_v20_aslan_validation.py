import unittest
from unittest.mock import patch
from v20_aslan_validation import evaluate
from v20_kabul import LINES
class ValidationTests(unittest.TestCase):
    def test_empty(self):
        v=evaluate([],90); self.assertEqual(v['eligible'],0); self.assertIsNone(v['lines']['2.5']['brier'])
    @patch('v20_aslan_validation.izin_var',return_value=True)
    @patch('v20_aslan_validation.predict')
    def test_no_leakage(self,predict,_):
        rows=[dict(lig='tur.1',ev='A',dep='B',tarih=f'2026-11-{day:02}T12:00:00Z',ev_gol=2,dep_gol=1) for day in (1,2,2,3)]
        def mock(f,past):
            self.assertNotIn('ev_gol',f); self.assertTrue(all(r['tarih']<f['tarih'] for r in past)); return dict(status='OK',choice='2.5 UST',probabilities={k:75 for k in LINES})
        predict.side_effect=mock; v=evaluate(rows,90); self.assertEqual(v['wins'],4); self.assertNotIn('exact_scores',v); self.assertAlmostEqual(v['lines']['2.5']['brier'],.0625)
