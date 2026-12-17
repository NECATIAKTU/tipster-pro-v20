import unittest
from v20_mersin_archive_audit import audit, ENGINES, LINES

def fixture():
    r=dict(id='l|1',lig='l',tarih='2026-01-01T12:00Z',kilit_zamani='2026-01-01T11:00Z',hesaplama_zamani='2026-01-01T10:00Z',ev_sahibi='A',deplasman='B',motorlar={e:dict.fromkeys(LINES,50) for e in ENGINES})
    h=dict(id='1',lig='l',tarih=r['tarih'],ev='A',dep='B',ev_gol=2,dep_gol=1)
    return r,h
class AuditTest(unittest.TestCase):
    def test_common(self):
        r,h=fixture(); a=audit([r],[h]); self.assertEqual(a['common_matches'],1); self.assertEqual(a['common'][ENGINES[0]]['brier']['2.5'],.25); self.assertFalse(a['production_gate'])
    def test_late(self):
        r,h=fixture(); r['kilit_zamani']=r['tarih']; self.assertEqual(audit([r],[h])['common_matches'],0)
    def test_duplicate(self):
        r,h=fixture(); self.assertEqual(audit([r,r],[h])['common_matches'],0); self.assertEqual(audit([r],[h,h])['common_matches'],0)
    def test_missing_motor(self):
        r,h=fixture(); r['motorlar'][ENGINES[0]]=None; a=audit([r],[h]); self.assertEqual(a['common_matches'],0); self.assertEqual(a['individual'][ENGINES[1]]['n'],1)
    def test_bad_probability(self):
        r,h=fixture(); r['motorlar'][ENGINES[0]]['2.5']=True; self.assertEqual(audit([r],[h])['common_matches'],0)
    def test_wrong_team(self):
        r,h=fixture(); h['ev']='C'; self.assertEqual(audit([r],[h])['common_matches'],0)
