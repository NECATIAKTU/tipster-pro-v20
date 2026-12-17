import unittest
from v20_pusula_identity_review import compare

def p(x,score=(2,1)):
    return dict(probabilities=[.9,x,.4,.2,.1,.05],experimental_score=list(score))
class ReviewTests(unittest.TestCase):
    def test_missing(self): self.assertEqual(compare(None,None)['status'],'missing_data')
    def test_eligible(self): self.assertEqual(compare(p(.7),p(.7))['status'],'eligible')
    def test_score(self):
        r=compare(p(.7,(1,0)),p(.7)); self.assertEqual(r['status'],'eligible'); self.assertEqual(r['shadow_line'],2.5); self.assertFalse(r['locked'])
    def test_alt(self): self.assertEqual(compare(p(.59),p(.7))['status'],'alternative_review')
    def test_near(self): self.assertEqual(compare(p(.61),p(.62))['status'],'near_threshold')
    def test_low(self): self.assertEqual(compare(p(.55),None)['status'],'low_probability')
    def test_invalid(self):
        with self.assertRaises(ValueError): compare(p(.95),None)
