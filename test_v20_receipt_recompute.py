import unittest
from unittest.mock import patch
from test_v20_lock_preview import PreviewTests
from v20_current_execution import make_receipt
from v20_receipt_recompute import verify_calculation

class RecomputeTests(unittest.TestCase):
    def test_match(self):
        r=PreviewTests().receipt()
        r=make_receipt(r['inputs'],r['output']['current_input'],dict(r['output'],run_id='test'))
        expected={k:v for k,v in r['output'].items() if k!='current_input'}
        with patch('v20_receipt_recompute.calculate_data',return_value=expected) as calc:
            self.assertFalse(verify_calculation(r)['production'])
            calc.assert_called_once_with({'run_id':'test'},r['inputs'],r['output']['window'])
    def test_rehashed_forgery(self):
        r=PreviewTests().receipt()
        r=make_receipt(r['inputs'],r['output']['current_input'],dict(r['output'],run_id='test'))
        expected={k:v for k,v in r['output'].items() if k!='current_input'}
        import copy
        forged=copy.deepcopy(expected)
        forged['rows'][0]['predictions']['A']['probabilities']['2.5']=99
        altered=make_receipt(r['inputs'],r['output']['current_input'],forged)
        with patch('v20_receipt_recompute.calculate_data',return_value=expected):
            with self.assertRaisesRegex(ValueError,'recomputation mismatch'): verify_calculation(altered)
