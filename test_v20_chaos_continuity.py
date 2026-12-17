import unittest
from unittest.mock import patch
from types import SimpleNamespace
from olympus_lab import chaos_x_v2 as chaos, engine_tournament as tournament
from olympus_lab.math_core import build_prediction

class ChaosContinuityTests(unittest.TestCase):
    def setUp(self):
        self.features = {'home':{'10':{'n':3,'total':3}},'away':{'10':{'n':3,'total':3}},'league':{'total_mean':3,'total_variance':2},'warnings':[]}
        self.fixture={'league':'eng.1'}
    def models(self,n):
        def calc(name):
            return lambda *a,**kw: build_prediction(name,{(2,1):0.6,(1,0):0.4})
        def fail(*a,**kw):
            raise ValueError('missing data')
        return {name:SimpleNamespace(calculate=calc(name) if i<n else fail) for i,name in enumerate(chaos.BASE_ENGINES)}
    def test_partial_candidates(self):
        for n in (2,3,4,5):
            with self.subTest(n=n), patch.object(tournament,'CANDIDATES',self.models(n)):
                p,e=tournament.candidate_predictions(self.features,[],self.fixture,chaos.new_state())
                self.assertIn('CHAOS X',p)
                self.assertEqual(len(p['CHAOS X']['diagnostics']['available_engines']),n)
                self.assertAlmostEqual(sum(p['CHAOS X']['diagnostics']['engine_weights'].values()),1)
    def test_single_candidate_not_enough(self):
        with patch.object(tournament,'CANDIDATES',self.models(1)):
            p,e=tournament.candidate_predictions(self.features,[],self.fixture,chaos.new_state())
            self.assertNotIn('CHAOS X',p)
            self.assertEqual(e['CHAOS X'],'INSUFFICIENT_VALID_BASE_ENGINES')
    def test_wrong_engine_identity(self):
        p={name:build_prediction(name,{(2,1):1}) for name in chaos.BASE_ENGINES[:2]}
        p[chaos.BASE_ENGINES[1]]=p[chaos.BASE_ENGINES[0]]
        with self.assertRaisesRegex(ValueError,'Insufficient valid'):
            chaos.calculate(self.features,p,'eng.1')
    def test_no_learning_during_prediction(self):
        state=chaos.new_state()
        with patch.object(tournament,'CANDIDATES',self.models(2)):
            tournament.candidate_predictions(self.features,[],self.fixture,state)
        self.assertEqual(state,chaos.new_state())
