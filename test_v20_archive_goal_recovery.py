import unittest
from datetime import date
from v20_archive_goal_recovery import merge
from olympus_lab.history_bridge import identity

class ArchiveRecoveryTest(unittest.TestCase):
    def row(self,day='2025-01-10',home='Alpha',away='Beta',goals=2,license='CC0-1.0'):
        return dict(league='eng.1',match_date=day,home=home,away=away,home_goals=goals,away_goals=1,license=license,research_eligible=True,source='OpenFootball')
    def bank(self): return dict(gecmis={},fikstur={},karantina={})
    def test_duplicate_and_conflict_preserve_existing(self):
        r=(date(2025,1,10),'eng.1',identity('eng.1','Alpha'),identity('eng.1','Beta'),2,1)
        out,c=merge([r],[{'records':[self.row(),self.row(goals=3),self.row(day='2025-01-11',away='Gamma')]}],self.bank())
        self.assertEqual(out,[r]); self.assertEqual(c,dict(duplicate=1,existing_conflict=1,near_existing=1))
    def test_candidate_conflicts(self):
        out,c=merge([],[{'records':[self.row(),self.row(goals=3)]}],self.bank()); self.assertFalse(out); self.assertEqual(c['candidate_conflict'],1)
    def test_identical_sources_count_once(self):
        out,c=merge([],[{'records':[self.row()]},{'records':[self.row()]}],self.bank()); self.assertEqual(len(out),1); self.assertEqual(c['added'],1)
    def test_license_and_near_date(self):
        out,c=merge([],[{'records':[self.row(license='unknown'),self.row(),self.row(day='2025-01-11',away='Gamma')]}],self.bank()); self.assertFalse(out); self.assertEqual(c,dict(ineligible=1,candidate_conflict=2))
if __name__=='__main__': unittest.main()
