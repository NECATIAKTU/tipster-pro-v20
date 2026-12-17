import unittest
from v20_target_league_research import audit
class TargetLeagueResearchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.r=audit()
    def test_bank(self):
        self.assertEqual(self.r['source_records'],2211)
        self.assertEqual(self.r['half_time_records'],2128)
    def test_unique_fixtures(self):
        self.assertEqual(len({r['id'] for r in self.r['rows']}),self.r['fixture_count'])
        self.assertEqual(self.r['fixture_count'],278)
    def test_no_publication(self):
        self.assertFalse(self.r['production'])
        self.assertTrue(all(not r['publish'] and not r['locked'] for r in self.r['rows']))
    def test_totals(self):
        for c in self.r['counts'].values():self.assertEqual(sum(c.values()),278)
    def test_no_unsafe_threshold(self):
        for r in self.r['rows']:
            for w in r['windows'].values():
                if w['status']=='candidate':self.assertTrue(any(p>=.65 for p in w['expanded_probabilities'][1:]))
if __name__=='__main__':unittest.main()
