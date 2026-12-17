import unittest,json,copy
from v20_summary_team189 import summary_team_matches
from v20_results184 import parse_event
from v20_event_probe import verify
from test_v20_event_probe import DATA,ROW,get

class ScopedLabel189(unittest.TestCase):
    def test_exact_evidence_pair_only(self):
        self.assertTrue(summary_team_matches('bra.1','Athletico-PR','Athletico Paranaense','3458','3458'))
        self.assertTrue(summary_team_matches('bra.1','Athletico Paranaense','Athletico-PR','3458','3458'))
        for a in [('bra.1','Athletico-PR','Athletico Paranaense',None,'3458'),('bra.1','Athletico-PR','Athletico Paranaense','3458','999'),('bra.2','Athletico-PR','Athletico Paranaense','3458','3458'),('bra.1','Athletico-PR','Athletico Paranaense U20','3458','3458'),('bra.1','Athletico-PR','Atlético-MG','3458','3458')]:
            self.assertFalse(summary_team_matches(*a))
    def test_parse_event_keeps_identity_checks(self):
        d=copy.deepcopy(DATA);h=d['header'];h['league']={'slug':'bra.1'};h.pop('leagues')
        c=h['competitions'][0]
        c['competitors'][0]['team']={'id':'3458','displayName':'Athletico Paranaense'}
        c['competitors'][1]['team']={'id':'2026','displayName':'São Paulo'}
        b=dict(event_id='123',league='bra.1',home='Athletico-PR',away='São Paulo',home_team_id='3458',away_team_id='2026',kickoff=c['date'])
        parse_event(json.dumps(d).encode(),b)
        c['competitors'][0]['team']['id']='999'
        with self.assertRaises(ValueError):parse_event(json.dumps(d).encode(),b)
    def test_verified_history_requires_matching_ids(self):
        d=copy.deepcopy(DATA);h=d['header'];h['league']={'slug':'bra.1'};h.pop('leagues')
        c=h['competitions'][0];c['competitors'][0]['team']={'id':'3458','displayName':'Athletico Paranaense'};c['competitors'][1]['team']={'id':'2026','displayName':'São Paulo'}
        row=dict(ROW,league='bra.1',home='Athletico-PR',away='São Paulo',home_team_id='3458',away_team_id='2026')
        self.assertEqual(verify(row,get(d))['status'],'MATCH_CONFIRMED_REVIEW_ONLY')
        row.pop('home_team_id');self.assertEqual(verify(row,get(d))['status'],'FAILED')
