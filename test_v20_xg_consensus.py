import unittest
from datetime import date
from v20_xg_consensus import consensus, consensus_research, MODELS, LINES
from v20_xg_distribution import tails

class ConsensusTests(unittest.TestCase):
    def models(self,mu):
        return dict(poisson=tails(mu),nb_2=tails(mu,2),nb_5=tails(mu,5),nb_10=tails(mu,10))
    def test_envelope(self):
        m=self.models(4); r=consensus(m)
        for k in LINES:
            v=[x[k] for x in m.values()]; self.assertEqual(r['lines'][k]['low'],min(v)); self.assertEqual(r['lines'][k]['high'],max(v))
    def test_no_escape(self):
        self.assertEqual(consensus(self.models(2))['research_candidate'],'RİSKLİ')
    def test_high(self):
        r=consensus(self.models(30)); self.assertEqual(r['research_candidate'],'6.5'); self.assertFalse(r['promotion_allowed'])
    def test_missing(self):
        self.assertIsNone(consensus_research([], 'a','b',date(2026,1,1))['consensus'])
    def test_invalid(self):
        m=self.models(4); m['poisson']['3.5']=float('nan')
        with self.assertRaises(ValueError): consensus(m)
    def test_incomplete(self):
        m=self.models(4); del m['nb_2']
        with self.assertRaises(ValueError): consensus(m)
    def test_nonmonotonic(self):
        m=self.models(4); m['poisson']['6.5']=1
        with self.assertRaises(ValueError): consensus(m)
