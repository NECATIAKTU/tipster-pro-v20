import unittest
from olympus_lab.features import team_records
from dunya_veri_merkezi.dogrulama import normalize
class TeamAlias(unittest.TestCase):
    def test_league_alias(self):
        r=dict(league='ned.1',home='Telstar 1963',away='AZ',home_key=normalize('Telstar 1963'),away_key=normalize('AZ'),home_goals=2,away_goals=1,date='2025-01-01')
        self.assertEqual(len(team_records([r],'Telstar',league='ned.1')),1)
        self.assertEqual(len(team_records([r],'AZ Alkmaar',league='ned.1')),1)
        self.assertEqual(team_records([r],'Telstar',league='sco.1'),[])
        self.assertEqual(team_records([r],'Telstar','away',league='ned.1'),[])
    def test_same_identity_excluded(self):
        r=dict(league='ned.1',home='Telstar',away='Telstar 1963',home_key='telstar',away_key='telstar 1963',home_goals=2,away_goals=1,date='2025-01-01')
        self.assertEqual(team_records([r],'Telstar',league='ned.1'),[])
