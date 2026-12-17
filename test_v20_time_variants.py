import unittest
from v20_kabul import normalize,isolate_time_variants
class TimeVariantsTests(unittest.TestCase):
    def row(self,t,league='eng.1',away='B'):
        return normalize(dict(lig=league,ev='A',dep=away,tarih=t,ev_gol=2,dep_gol=1),'X')
    def test_hold_both(self):
        a,b=[self.row('2026-12-12T'+t+'Z') for t in ('12:00','13:00')]
        self.assertEqual(isolate_time_variants([a,b]),([] ,[[a,b]]))
    def test_distinct_league(self):
        a=self.row('2026-12-12T12:00Z'); b=self.row('2026-12-12T13:00Z','eng.2')
        self.assertEqual(isolate_time_variants([a,b]),([a,b],[]))
    def test_distinct_date(self):
        a=self.row('2026-12-12T12:00Z'); b=self.row('2026-12-13T13:00Z')
        self.assertEqual(isolate_time_variants([a,b]),([a,b],[]))
    def test_distinct_opponent(self):
        a=self.row('2026-12-12T12:00Z'); b=self.row('2026-12-12T13:00Z',away='C')
        self.assertEqual(isolate_time_variants([a,b]),([a,b],[]))
