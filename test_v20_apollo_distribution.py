import math
import unittest
from unittest.mock import patch
from olympus_lab import apollo_x_v2 as model

class ApolloDistributionTests(unittest.TestCase):
    def test_empirical_mean(self):
        for expected in (0.1, 1.5, 4.5, 8.0):
            p = model.empirical_distribution([0, 1, 1, 2, 3, 6]*20, expected)
            self.assertAlmostEqual(math.fsum(p), 1)
            self.assertAlmostEqual(math.fsum(k*v for k,v in enumerate(p)), expected, places=8)
            self.assertTrue(all(v >= 0 for v in p))
    def test_insufficient_training_returns_baseline(self):
        rows = [dict(league='jpn.1', date='2026-01-01', id=str(i), home_goals=1, away_goals=2) for i in range(30)]
        baseline = {'expected_goals': {'total': 3, 'home': 1.5}, 'diagnostics': {}, 'marker': 123}
        with patch.object(model.apollo_x, 'calculate', return_value=baseline):
            result = model.calculate({}, history=rows, fixture={'league':'jpn.1','date':'2026-01-02'})
        self.assertEqual(result['marker'], 123)
        self.assertEqual(result['diagnostics']['training_status'], 'INSUFFICIENT_TRAINING')
    def test_weights_chronological(self):
        rows = [dict(date=f'2026-01-{i//3+1:02d}', home_goals=i%4, away_goals=1) for i in range(60)]
        fit = model.learn_distribution_weights(rows)
        self.assertEqual(fit['tested'], 30)
        self.assertEqual(fit['status'], 'FITTED')
        self.assertAlmostEqual(sum(fit['weights'].values()), 1)
        self.assertEqual(fit, model.learn_distribution_weights(list(reversed(rows))))
