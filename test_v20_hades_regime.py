import unittest
from datetime import date, timedelta
from unittest.mock import patch
from olympus_lab import hades_x_v2 as model

class HadesRegimeTests(unittest.TestCase):
    def rows(self, varied=True):
        return [dict(league='col.1', date=str(date(2026,1,1)+timedelta(days=i)), id=str(i), home_key='a', away_key='b', home_goals=i%6 if varied else 2, away_goals=0) for i in range(30)]
    def fixture(self, away='b'):
        return dict(league='col.1',date='2026-02-01',home_key='a',away_key=away)
    def test_unknown_team(self):
        with patch.object(model.hades_x,'calculate',return_value={'diagnostics':{}}):
            r=model.calculate({},history=self.rows(),fixture=self.fixture('unknown'))
        self.assertEqual(r['diagnostics']['training_status'],'INSUFFICIENT_TEAM_HISTORY')
    def test_missing_regimes(self):
        with patch.object(model.hades_x,'calculate',return_value={'diagnostics':{}}):
            r=model.calculate({},history=self.rows(False),fixture=self.fixture())
        self.assertEqual(r['diagnostics']['training_status'],'INSUFFICIENT_REGIME_SUPPORT')
    def test_fitted(self):
        with patch.object(model.hades_x,'calculate',return_value={'expected_goals':{'home':1.5,'away':1.2}}):
            r=model.calculate({'league':{'total_mean':2.5},'warnings':[]},history=self.rows(),fixture=self.fixture())
        self.assertEqual(r['diagnostics']['training_status'],'FITTED')
        self.assertAlmostEqual(sum(r['distribution'].values()),1)
    def test_same_day_sample(self):
        rows=[dict(r,date='2026-01-01') for r in self.rows()]
        with patch.object(model.hades_x,'calculate',return_value={'diagnostics':{}}):
            r=model.calculate({},history=rows,fixture=self.fixture())
        self.assertTrue(r['diagnostics']['fallback_used'])
