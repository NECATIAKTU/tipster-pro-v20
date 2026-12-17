import unittest, sys, json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent/'mersin_lab'))
import panel_aktarim as p
class PanelContinuity(unittest.TestCase):
    def test_fault_does_not_stop_other_fixture(self):
        fixtures=[dict(id='a',lig='eng.1',tarih='2099-01-01T12:00Z',ev='A',dep='B'),dict(id='b',lig='ger.1',tarih='2099-01-01T12:00Z',ev='C',dep='D')]
        data=dict(fikstur=fixtures,ligler={},takimlar={},mac_sayisi=0)
        with TemporaryDirectory() as d, patch.object(p,'CIKTI',Path(d)/'panel.json'), patch.object(p,'hazirla',return_value=data), patch.object(p,'pusula',side_effect=ValueError('fault')), patch.object(p,'tempo',return_value=[.8,.7,.6,.5,.4,.3]):
            p.aktar(); rows=json.loads(p.CIKTI.read_text())['maclar']
        self.assertEqual(rows[0]['durum'],'MOTOR_HATASI'); self.assertEqual(rows[1]['olasiliklar']['2.5'],70); self.assertIsNone(rows[1]['motorlar']['PUSULA X'])
    def test_mix_across_owners_without_leaking_components(self):
        fixture=dict(id='c',lig='fra.1',tarih='2099-01-01T12:00Z',ev='A',dep='B')
        data=dict(fikstur=[fixture],ligler={},takimlar={},mac_sayisi=0)
        values=[.8,.7,.6,.5,.4,.3]
        with TemporaryDirectory() as d, patch.object(p,'CIKTI',Path(d)/'panel.json'), patch.object(p,'hazirla',return_value=data), patch.object(p,'pusula',return_value=values), patch.object(p,'atlas',return_value=values), patch.object(p,'tempo',return_value=values):
            p.aktar(); row=json.loads(p.CIKTI.read_text())['maclar'][0]
        self.assertEqual(row['gosterilen_motor'],'MERSIN')
        self.assertEqual(row['motorlar']['MERSIN']['2.5'],70)
        self.assertTrue(all(v is None for k,v in row['motorlar'].items() if k!='MERSIN'))
    def test_mix_does_not_hide_owner_failure(self):
        fixture=dict(id='a',lig='eng.1',tarih='2099-01-01T12:00Z',ev='A',dep='B')
        data=dict(fikstur=[fixture],ligler={},takimlar={},mac_sayisi=0)
        values=[.8,.7,.6,.5,.4,.3]
        with TemporaryDirectory() as d, patch.object(p,'CIKTI',Path(d)/'panel.json'), patch.object(p,'hazirla',return_value=data), patch.object(p,'pusula',return_value=None), patch.object(p,'atlas',return_value=values), patch.object(p,'tempo',return_value=values):
            p.aktar(); report=json.loads(p.CIKTI.read_text())
        row=report['maclar'][0]
        self.assertEqual(row['gosterilen_motor'],'MERSIN')
        self.assertEqual(row['motor_durumlari']['PUSULA X'],'YETERSIZ_VERI')
        self.assertEqual(report['motor_kapsami']['PUSULA X']['hesaplandi'],0)
        self.assertEqual(report['motor_kapsami']['MERSIN']['hesaplandi'],1)
        self.assertNotIn('ATLAS X',report['motor_kapsami'])
    def test_bad_probability(self):
        for x in ([True]*6,[.1,.2,.1,.1,.1,.1],[float('nan')]*6):
            with self.assertRaises(ValueError): p.yuzdeler(x)
if __name__=='__main__': unittest.main()
