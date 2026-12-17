import unittest
from unittest.mock import patch
from v20_current_execution import check_continuity

class ContinuityTests(unittest.TestCase):
    def receipt(self, date, rows):
        return {'output':{'as_of':date},'inputs':{'history.json':rows}}
    def test_retained(self):
        r={'lig':'eng.1','ev':'A','dep':'B','tarih':'2026-01-01T00:00:00+00:00','ev_gol':2,'dep_gol':1}
        n=dict(r,tarih='2026-01-02T00:00:00+00:00')
        with patch('v20_current_execution.validate_receipt'):
            self.assertEqual(check_continuity(self.receipt('2026-01-03T00:00:00+00:00',[r]),self.receipt('2026-01-04T00:00:00+00:00',[r,n])),(1,1))
            for rows in ([],[dict(r,ev_gol=9)]):
                with self.assertRaises(ValueError):check_continuity(self.receipt('2026-01-03T00:00:00+00:00',[r]),self.receipt('2026-01-04T00:00:00+00:00',rows))
    def test_old_timestamp(self):
        r=self.receipt('2026-01-03T00:00:00+00:00',[])
        with patch('v20_current_execution.validate_receipt'), self.assertRaises(ValueError):check_continuity(r,r)
