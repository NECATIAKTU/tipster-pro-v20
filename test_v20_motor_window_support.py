import unittest
from test_v20_motor_inputs import TestInputs
from v20_motor_window_support import ExtendedMotorInputs, coverage
class TestExtended(unittest.TestCase):
    def setUp(self):
        self.base=TestInputs(); self.base.setUp()
        self.base.h.append(dict(self.base.h[0],tarih='2026-02-01T00:00:00+00:00'))
        b=self.base; self.g=ExtendedMotorInputs(b.h,b.t,b.d,b.d)
    def test_extension(self):
        self.assertEqual(len(self.g.get('m',365)['history']),2)
    def test_parity(self):
        for d in (90,150,180): self.assertEqual(self.g.get('m',d),self.base.gate().get('m',d))
    def test_isolation(self):
        self.g.get('m',365)['history'][0]['ev']='X'; self.assertEqual(self.g.get('m',365)['history'][0]['ev'],'A')
    def test_coverage(self):
        self.assertEqual(coverage(self.g)['coverage']['365'],0)
