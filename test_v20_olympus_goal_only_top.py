import unittest
from datetime import datetime, timezone, timedelta
from olympus_lab.top_lists import build_top_lists

class GoalOnlyTopTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 15, 8, tzinfo=timezone.utc)
        self.row = dict(engine='ZEUS X', league='fra.1', status='BEKLIYOR',
                        kickoff=(self.now+timedelta(hours=5)).isoformat(),
                        match_id='a', home='A', away='B',
                        probabilities={'2.5': .8, '3.5': .7, '4.5': .4, '5.5': .2, '6.5': .1})
    def picks(self, rows):
        return build_top_lists(rows, self.now)['ZEUS X']['TOP5']['predictions']
    def test_no_score_required(self):
        pick, = self.picks({'a':self.row})
        self.assertEqual(pick['line'], 2.5)
        self.assertNotIn('score', pick)
        self.assertNotIn('score_probability', pick)
    def test_invalid_line_does_not_remove_valid_line(self):
        self.row['probabilities']={'2.5':True,'3.5':.7,'4.5':float('nan'),'5.5':2,'6.5':None}
        pick, = self.picks({'a':self.row})
        self.assertEqual(pick['line'], 3.5)
    def test_bad_date_does_not_stop_other_match(self):
        self.assertEqual(len(self.picks({'bad':dict(self.row,kickoff='bad'), 'a':self.row})),1)
    def test_country_guard(self):
        self.assertEqual(self.picks({'a':dict(self.row,league='eng.1')}),[])
    def test_legacy_score_not_exported(self):
        self.assertEqual(self.picks({'a':dict(self.row,score=[1,1],score_probability=.12)}),self.picks({'a':self.row}))
