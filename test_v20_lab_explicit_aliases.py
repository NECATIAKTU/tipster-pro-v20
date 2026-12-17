import unittest
from datetime import datetime, timezone
from mersin_lab.team_keys import team_key, aliases
from mersin_lab.shared_history import merge_history

class ExplicitAliases(unittest.TestCase):
    def test_netherlands(self):
        self.assertEqual(team_key('ned.1','Telstar'),team_key('ned.1','Telstar 1963'))
        self.assertEqual(team_key('ned.1','AZ Alkmaar'),team_key('ned.1','AZ'))
    def test_scope(self):
        self.assertNotEqual(team_key('ned.2','Telstar'),team_key('ned.2','Telstar 1963'))
    def test_no_fuzzy(self):
        self.assertNotEqual(team_key('ned.1','Ajax II'),team_key('ned.1','Ajax'))
    def test_preserve_prior(self):
        self.assertEqual(team_key('eng.1','Manchester United'),'man united')
        self.assertEqual(team_key('ger.2','VfL Osnabruck'),'vfl osnabrück')
    def test_no_cycles(self):
        for league, mapping in aliases().items():
            for source in mapping:
                seen=set(); key=source
                while key in mapping and mapping[key]!=key:
                    self.assertNotIn(key,seen); seen.add(key); key=mapping[key]
    def test_duplicate_recovery(self):
        r=dict(lig='ned.1',ev='Telstar',dep='AZ',tarih='2026-10-01T12:00:00Z',ev_gol=2,dep_gol=1,kaynaklar=['DVM'])
        local=[dict(r,ev='Telstar 1963',dep='AZ Alkmaar')]
        rows, report=merge_history(local,[r],now=datetime(2026,12,14,tzinfo=timezone.utc))
        self.assertEqual(rows,local);self.assertEqual(report['duplicate'],1)
