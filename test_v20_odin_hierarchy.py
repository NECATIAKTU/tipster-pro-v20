import unittest
from unittest.mock import patch
from olympus_lab import odin_x_v2 as model

class OdinHierarchyTests(unittest.TestCase):
    def rows(self):
        return [dict(league='usa.1',date='2026-01-01',id=str(i),home_key='a',away_key='b',home_goals=2,away_goals=1) for i in range(30)]
    def test_unknown_team_falls_back(self):
        with patch.object(model.odin_x,'calculate',return_value={'diagnostics':{},'marker':1}):
            r=model.calculate({},history=self.rows(),fixture=dict(league='usa.1',date='2026-01-02',home_key='a',away_key='unknown'))
        self.assertEqual(r['marker'],1)
        self.assertEqual(r['diagnostics']['training_status'],'INSUFFICIENT_TEAM_HISTORY')
    def test_known_teams_fit(self):
        r=model.calculate({'warnings':[]},history=self.rows(),fixture=dict(league='usa.1',date='2026-01-02',home_key='a',away_key='b'))
        self.assertEqual(r['diagnostics']['training_status'],'FITTED')
    def test_same_day_and_other_league_excluded(self):
        rows=self.rows()+[dict(self.rows()[0],date='2026-01-02',id='future'),dict(self.rows()[0],league='mex.1',id='other')]
        self.assertEqual(len(model.eligible_history(rows,dict(league='usa.1',date='2026-01-02'))),30)
