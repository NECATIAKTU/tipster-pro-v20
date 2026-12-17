import unittest
from copy import deepcopy
from datetime import datetime, timezone, timedelta
from top_elit_motoru import calibration

NOW=datetime(2026,12,3,tzinfo=timezone.utc)
def record():
    t=NOW-timedelta(days=2)
    return dict(kimlik='x',durum='DOGRULANDI',mac=dict(id='x',lig_kodu='eng.1',tarih=t.isoformat(),hesaplama_zamani_utc=(t-timedelta(hours=2)).isoformat(),tahmin={'2.5_ust':70}),kilit_zamani_utc=(t-timedelta(hours=1)).isoformat(),sonuc_dogrulama_zamani_utc=(t+timedelta(hours=3)).isoformat(),sonuc=dict(ev_gol=2,dep_gol=1,toplam_gol=3,skor='2-1'))
class CalibrationConflicts(unittest.TestCase):
    def test_exact_duplicate(self):
        r=record(); self.assertEqual(calibration([r,deepcopy(r)],NOW)[(2.5,7)][0],1)
    def test_conflicting_result_order_independent(self):
        r=record(); q=deepcopy(r); q['sonuc'].update(ev_gol=0,toplam_gol=1,skor='0-1')
        self.assertFalse(calibration([r,q],NOW)); self.assertFalse(calibration([q,r],NOW))
    def test_conflicting_probability(self):
        r=record(); q=deepcopy(r); q['mac']['tahmin']['2.5_ust']=80
        self.assertFalse(calibration([r,q],NOW))
    def test_identity_and_future(self):
        r=record(); r['mac']['id']='other'; self.assertFalse(calibration([r],NOW))
        r=record(); r['sonuc_dogrulama_zamani_utc']=NOW.isoformat(); self.assertFalse(calibration([r],NOW))
