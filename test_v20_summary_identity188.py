import copy,json,unittest
from datetime import datetime,timezone
from v20_summary_identity188 import summary_league_matches
from v20_results184 import parse_event
from v20_event_probe import verify
from test_v20_event_probe import DATA,ROW,get
from test_v20_fixture_bindings185 import receipt,response

class SummaryIdentity188(unittest.TestCase):
    def test_singular_and_legacy(self):
        self.assertTrue(summary_league_matches({'league':{'slug':'ita.1'}},'ita.1'))
        self.assertTrue(summary_league_matches({'leagues':[{'slug':'ita.1'}]},'ita.1'))
        self.assertTrue(summary_league_matches({'league':{'slug':'ita.1'},'leagues':[{'slug':'ita.1'}]},'ita.1'))
    def test_conflict_never_preferred(self):
        for x in ({},{'league':None},{'league':{'slug':'ita.2'}},{'leagues':[]},{'league':{'slug':'ita.1'},'leagues':[{'slug':'ita.2'}]},{'league':{'slug':'ita.2'},'leagues':[{'slug':'ita.1'}]},{'leagues':[{'slug':'ita.1'},{'slug':'ita.2'}]}, {'league':{'name':'Italian Serie A'}}):
            self.assertFalse(summary_league_matches(x,'ita.1'))
    def test_history_verifier_real_schema(self):
        d=copy.deepcopy(DATA);d['header']['league']=d['header'].pop('leagues')[0]
        self.assertEqual(verify(ROW,get(d))['status'],'MATCH_CONFIRMED_REVIEW_ONLY')
        d['header']['leagues']=[{'slug':'eng.2'}]
        self.assertEqual(verify(ROW,get(d))['status'],'FAILED')
    def test_fixture_verifier_real_schema_keeps_all_identity_checks(self):
        r=receipt();d=response(r);h=d['header'];h['league']=h.pop('leagues')[0]
        src=next(iter(r['output']['current_input']['fixture_identities'].values()))
        b=dict(event_id=src['event_id'],league=src['league'],home=src['home'],away=src['away'],home_team_id=src['home_team_id'],away_team_id=src['away_team_id'],kickoff=src['kickoff'])
        parse_event(json.dumps(d).encode(),b)
        for mutate in (lambda v:v['header']['league'].update(slug='eng.2'),lambda v:v['header']['competitions'][0]['competitors'][0]['team'].update(id='987'),lambda v:v['header']['competitions'][0].update(date='2026-12-30T12:00:00Z')):
            bad=copy.deepcopy(d);mutate(bad)
            with self.assertRaises(ValueError):parse_event(json.dumps(bad).encode(),b)
