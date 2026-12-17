import unittest
from olympus_lab.zeus_x_v2 import fit_rho, eligible_history

class ZeusChronology(unittest.TestCase):
    def test_same_day_order_invariance(self):
        rows = [dict(date=f'2026-01-{i//5+1:02}', home_goals=i%3, away_goals=i%2) for i in range(100)]
        self.assertAlmostEqual(fit_rho(rows)['rho'], fit_rho(list(reversed(rows)))['rho'], places=10)
    def test_single_day_does_not_train_on_itself(self):
        rows = [dict(date='2026-01-01', home_goals=0, away_goals=0) for _ in range(100)]
        self.assertEqual(fit_rho(rows)['status'], 'LOW_SCORE_SAMPLE')
    def test_future_and_foreign_league_excluded(self):
        rows=[dict(id=str(i),date=d,league=l,home_goals=1,away_goals=0) for i,(d,l) in enumerate([('2026-01-01','fra.1'),('2026-01-02','fra.1'),('2026-01-01','ned.1')])]
        self.assertEqual(len(eligible_history(rows,dict(date='2026-01-02',league='fra.1'))),1)
