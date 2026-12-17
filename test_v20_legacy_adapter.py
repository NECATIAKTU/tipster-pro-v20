import unittest
from v20_legacy_adapter import team_stats, v19_row, checked, execute
from v20_kabul import LINES
class TestLegacyAdapter(unittest.TestCase):
    def test_chronology_and_venue(self):
        rows=[dict(ev='A',dep='B',ev_gol=2,dep_gol=1,tarih='2026-01-02T00:00:00Z'),dict(ev='B',dep='A',ev_gol=0,dep_gol=3,tarih='2026-01-01T00:00:00Z')]
        a=team_stats(rows)['A']; self.assertEqual(a['son_maclar'],[(3,0),(2,1)]); self.assertEqual((a['ev_attigi'],a['dep_attigi'],a['mac']),(2,3,2))
    def test_fixture_no_score(self):
        r=v19_row(dict(lig='x',ev='A',dep='B',tarih='2026-01-02T00:00:00Z')); self.assertNotIn('ev_gol',r)
    def test_invalid_vector(self):
        with self.assertRaises(ValueError): checked({k+'_ust':i for i,k in enumerate(LINES)})
    def test_empty_history_no_pick(self):
        class Gate:
            def get(self,i,d): return dict(fixture=dict(lig='x',ev='A',dep='B',tarih='2026-01-02T00:00:00Z'),history=[])
        r=execute(Gate(),'x',90); self.assertEqual(r['predictions'],{}); self.assertFalse(r['production']); self.assertEqual(len(r['unavailable']),2)

    def test_boolean_probability_rejected(self):
        with self.assertRaises(ValueError): checked({k+'_ust':True for k in LINES})
    def test_v18_failure_does_not_stop_v19(self):
        from unittest.mock import patch
        class Gate:
            def get(self,i,d): return dict(fixture=dict(lig='x',ev='A',dep='B',tarih='2026-01-02T00:00:00Z'),history=[])
        with patch('v20_legacy_adapter.team_stats',side_effect=ValueError('bad stats')), patch('v20_legacy_adapter.sanitize',return_value=([],[])), patch('v20_legacy_adapter.forecast',return_value=dict(durum='MODEL_HESAPLANDI',olasiliklar={k+'_ust':60 for k in LINES})):
            result=execute(Gate(),'x',90)
        self.assertIn('V19',result['predictions']); self.assertIn('V18 GOL MODELI',result['unavailable'])
    def test_v19_failure_preserves_v18(self):
        from unittest.mock import patch
        class Gate:
            def get(self,i,d): return dict(fixture=dict(lig='x',ev='A',dep='B',tarih='2026-01-02T00:00:00Z'),history=[{}]*30)
        with patch('v20_legacy_adapter.team_stats',return_value={'A':{'mac':5},'B':{'mac':5}}), patch('v20_legacy_adapter.mac_analizi',return_value={k+'_ust':60 for k in LINES}), patch('v20_legacy_adapter.v19_row',side_effect=ValueError('bad history')):
            result=execute(Gate(),'x',90)
        self.assertIn('V18 GOL MODELI',result['predictions']); self.assertIn('V19',result['unavailable'])

    def test_scan_continues_after_fixture_error(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        from v20_legacy_adapter import scan
        gate=SimpleNamespace(fixtures={'a':{},'b':{}})
        with patch('v20_legacy_adapter.execute',side_effect=[ValueError('bad fixture'),{'predictions':{'V19':{}},'unavailable':{}}]):
            r=scan(gate,90)
        self.assertEqual(r['engine_outputs'],{'V19':1})
        self.assertEqual(set(r['fixture_errors']),{'a'})
        self.assertEqual(r['unavailable'],{'V18 GOL MODELI':1,'V19':1})
