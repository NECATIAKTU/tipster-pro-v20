import unittest
from v20_gap_fetch import parse,collect,CATALOGUE
class TestFetch(unittest.TestCase):
    def row(self,**kw):
        return dict(date='2025-01-01',team1='A',team2='B',score={'ft':[2,1]},**kw)
    def test_valid(self):
        self.assertEqual(len(parse({'matches':[self.row(),self.row()]},'pol.1','2026-01-01')),1)
    def test_future(self):
        self.assertEqual(parse({'matches':[self.row()]},'pol.1','2025-01-01'),[])
    def test_conflict(self):
        r=self.row(); r['score']={'ft':[0,0]}
        self.assertEqual(parse({'matches':[self.row(),r]},'pol.1','2026-01-01'),[])
    def test_failure_isolation(self):
        def fetch(url):
            if 'norway' in url: raise OSError('offline')
            return {'matches':[self.row()]}
        result=collect('2026-01-01',fetch)
        self.assertEqual(len(result['records']),len(CATALOGUE)-1)
        self.assertFalse(result['production'])
