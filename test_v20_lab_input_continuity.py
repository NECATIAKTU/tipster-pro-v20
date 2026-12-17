import unittest, sys
from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory
import json
sys.path.insert(0, str(Path(__file__).resolve().parent / 'mersin_lab'))
import entegrasyon, veri_baglantisi

class InputContinuity(unittest.TestCase):
    def test_history_bad_rows_do_not_stop_valid(self):
        good=dict(id='good',lig='ger.3',ev='Alpha',dep='Beta',tarih='2020-01-01T12:00Z',ev_gol=2,dep_gol=1)
        bad=[None,dict(good,id='bad-date',tarih='bad'),dict(good,id='bad-team',ev=None),dict(good,id='same',dep='Alpha'),dict(good,id='bad-score',ev_gol=True)]
        with patch.object(entegrasyon,'verileri_al',return_value={'gecmis':bad+[good],'fikstur':[]}):
            r=entegrasyon.hazirla()
        self.assertEqual(r['mac_sayisi'],1)
        self.assertEqual(len(r['gecmis_hatalari']),5)
        self.assertEqual(r['takimlar'][('ger.3','h','alpha')],[good])
    def test_fixture_bad_rows_do_not_stop_valid(self):
        good={'kimlik':'ok','mac':dict(lig_kodu='ger.3',tarih='2099-01-01T12:00Z',ev_sahibi='Alpha',deplasman='Beta')}
        with TemporaryDirectory() as d:
            path=Path(d)/'fixtures.json'; path.write_text(json.dumps([None,{},dict(good,kimlik=None),good]))
            with patch.object(veri_baglantisi,'SOURCE',path):
                r=veri_baglantisi.verileri_al()
        self.assertEqual([m['id'] for m in r['fikstur']],['ok'])
        self.assertEqual(len(r['fikstur_hatalari']),3)

    def test_fixture_identity_conflict_and_duplicate(self):
        def fixture(ident, away='Beta', league='ger.3'):
            return {'kimlik':ident,'mac':dict(lig_kodu=league,tarih='2099-01-01T12:00Z',ev_sahibi='Alpha',deplasman=away)}
        records=[fixture('duplicate'),fixture('duplicate'),fixture('conflict'),fixture('conflict','Gamma'),fixture('other'),fixture('duplicate',league='ger.2')]
        with TemporaryDirectory() as d:
            path=Path(d)/'fixtures.json'; path.write_text(json.dumps(records))
            with patch.object(veri_baglantisi,'SOURCE',path):
                r=veri_baglantisi.verileri_al()
        self.assertEqual([(m['lig'],m['id']) for m in r['fikstur']],[('ger.3','duplicate'),('ger.3','other'),('ger.2','duplicate')])
        self.assertEqual(len(r['fikstur_hatalari']),2)

    def test_fixture_alias_self_match(self):
        record={'kimlik':'same','mac':dict(lig_kodu='ger.3',tarih='2099-01-01T12:00Z',ev_sahibi='Alpha FC',deplasman='Alpha')}
        with TemporaryDirectory() as d:
            path=Path(d)/'fixtures.json'; path.write_text(json.dumps([record]))
            with patch.object(veri_baglantisi,'SOURCE',path), patch.object(veri_baglantisi,'team_key',side_effect=lambda league, name: name.lower().removesuffix(' fc')):
                r=veri_baglantisi.verileri_al()
        self.assertEqual(r['fikstur'],[])
        self.assertEqual(len(r['fikstur_hatalari']),1)
