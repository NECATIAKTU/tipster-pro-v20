import unittest
from v20_no_escape_audit import audit
from v20_kabul import LINES

class NoEscape(unittest.TestCase):
    def run_case(self, values):
        row = dict(experimental_line=1.5, candidates=[dict(line=float(k), probability=v) for k,v in zip(LINES,values)])
        return audit({'engines': {'X': {'matches': [row]}}})['engines']['X']
    def test_risky(self): self.assertEqual(self.run_case([.99,.64,.4,.3,.2,.1])['RISKLI'],1)
    def test_high(self): self.assertEqual(self.run_case([.99,.9,.8,.65,.2,.1])['4.5 UST'],1)
    def test_incomplete(self): self.assertEqual(self.run_case([.99,.9])['invalid'],1)
    def test_nonmonotone(self): self.assertEqual(self.run_case([.99,.6,.8,.5,.2,.1])['invalid'],1)
    def test_bool(self): self.assertEqual(self.run_case([True,.6,.4,.3,.2,.1])['invalid'],1)
