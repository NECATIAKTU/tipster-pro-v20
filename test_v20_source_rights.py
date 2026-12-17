import unittest
from datetime import date
from v20_source_rights import audit,eligible_for_public
class Rights(unittest.TestCase):
 def test_hold(self):
    self.assertFalse(eligible_for_public('Football-Data'))
 def test_no_implicit_permission(self):
    self.assertFalse(eligible_for_public('OpenFootball'))
 def test_open_explicit(self):
    self.assertTrue(eligible_for_public('OpenFootball',True))
 def test_unknown(self):
    self.assertFalse(eligible_for_public('unknown',True))
 def test_window(self):
    r=audit([{'kaynak':'Football-Data','tarih':'2026-01-01','lig_kodu':'fin.1'},{'kaynak':'Football-Data','tarih':'2020-01-01'},{'kaynak':'Football-Data','tarih':'2026-12-14'},{'kaynak':'OpenFootball','tarih':'2026-01-01'}],date(2026,12,14))
    self.assertEqual(r['count'],1);self.assertEqual(r['production_promoted'],0)
 def test_invalid(self):
    self.assertEqual(audit([{'kaynak':'Football-Data','tarih':'bad'}],date(2026,12,14))['invalid_dates'],1)
