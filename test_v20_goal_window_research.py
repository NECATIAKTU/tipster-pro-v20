import unittest
from datetime import date,timedelta
from v20_goal_window_research import evaluate_windows

class WindowResearchTest(unittest.TestCase):
    def row(self,d):
        return dict(league='test',date=d.isoformat(),home='A',away='B',home_goals=2,away_goals=1)
    def test_empty(self):
        self.assertIsNone(evaluate_windows([])['windows'][90]['2.5']['brier'])
    def test_common(self):
        rows=[self.row(date(2025,1,1)+timedelta(days=i*2)) for i in range(50)]
        r=evaluate_windows(rows)
        self.assertEqual(r['common'],20)
        self.assertEqual(r['coverage'],{90:20,150:20,180:20})
    def test_old_data(self):
        rows=[self.row(date(2025,1,1)+timedelta(days=i*3)) for i in range(40)]
        r=evaluate_windows(rows)
        self.assertEqual(r['coverage'][90],10)
        self.assertEqual(r['common'],10)
    def test_duplicate(self):
        row=self.row(date(2025,1,1))
        with self.assertRaises(ValueError): evaluate_windows([row,row])
