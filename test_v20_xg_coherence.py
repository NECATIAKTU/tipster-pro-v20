import unittest
from v20_xg_coherence import reconcile

def row(line,p,mid='a'): return dict(match_id=mid,line=line,adjusted=p)
class TestCoherence(unittest.TestCase):
    def test_crossing(self):
        r=reconcile([row('2.5',.4),row('3.5',.8)])['records']; self.assertAlmostEqual(r[0]['coherent'],.6); self.assertEqual(r[0]['coherent'],r[1]['coherent'])
    def test_ordered(self):
        self.assertEqual([r['coherent'] for r in reconcile([row('2.5',.8),row('6.5',.1)])['records']],[.8,.1])
    def test_sparse(self):
        self.assertEqual(len(reconcile([row('4.5',.2)])['records']),1)
    def test_no_escape(self):
        with self.assertRaises(ValueError): reconcile([row('1.5',.9)])
    def test_duplicate(self):
        with self.assertRaises(ValueError): reconcile([row('2.5',.4)]*2)
    def test_isolation(self):
        self.assertEqual([r['coherent'] for r in reconcile([row('2.5',.2),row('3.5',.9,'b')])['records']],[.2,.9])
