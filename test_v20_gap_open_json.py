import json,unittest
from datetime import date
from v20_gap_open_json import parse
class OpenGapTests(unittest.TestCase):
    def test_completed_only_and_provenance(self):
        rows=[dict(date='2026-08-01',team1='A',team2='B',score={'ft':[2,1]}),dict(date='2026-08-02',team1='A',team2='B',score=[0,0]),dict(date='2026-08-03',team1='C',team2='D'),dict(date='2026-12-15',team1='E',team2='F',score=[1,1]),dict(date='2026-08-04',team1='A',team2='A',score=[1,1]),dict(date='2026-08-05',team1='A',team2='B',score=[True,1])]
        r=parse(json.dumps({'matches':rows}).encode(),'2026-27','en.3',date(2026,12,15)); self.assertEqual(len(r['records']),2); self.assertEqual(r['pending'],2); self.assertEqual(r['rejected'],2); self.assertEqual(r['records'][0]['league'],'eng.3'); self.assertFalse(r['records'][0]['production']); self.assertEqual(r['records'][0]['source_sha256'],r['sha256'])
    def test_wrong_league(self):
        with self.assertRaises(ValueError): parse(b'{}','2026-27','bad',date(2026,12,15))

    def test_calendar_season(self):
        raw=json.dumps({'matches':[dict(date='2026-01-28',team1='A',team2='B',score={'ft':[2,1]}),dict(date='2025-12-31',team1='C',team2='D',score={'ft':[1,0]})]}).encode()
        r=parse(raw,'2026','br.1',date(2026,12,15)); self.assertEqual(len(r['records']),1); self.assertEqual(r['rejected'],1); self.assertEqual(r['records'][0]['league'],'bra.1')
        with self.assertRaises(ValueError): parse(raw,'2026-27','br.1',date(2026,12,15))

    def test_brazil_alias_scope_and_provenance(self):
        from v20_gap_open_json import align_archive
        rows=[dict(league='bra.1',home='CA Mineiro',away='EC Vitória'),dict(league='arg.1',home='CA Mineiro',away='EC Vitória')]
        result=align_archive(dict(records=rows))['records']; self.assertEqual(result[0]['home'],'Atlético-MG'); self.assertEqual(result[0]['away'],'Vitória'); self.assertEqual(result[0]['source_home'],'CA Mineiro'); self.assertEqual(result[1],rows[1]); self.assertEqual(rows[0]['home'],'CA Mineiro')

    def test_germany_alias_scope(self):
        from v20_gap_open_json import align_archive
        from olympus_lab.history_bridge import identity
        source=dict(league='ger.1',home='1. FC Union Berlin',away='TSG 1899 Hoffenheim')
        other=dict(source,league='ger.2')
        first,second=align_archive(dict(records=[source,other]))['records']
        self.assertEqual(identity('ger.1',first['home']),identity('ger.1','Union Berlin'))
        self.assertEqual(identity('ger.1',first['away']),identity('ger.1','TSG Hoffenheim'))
        self.assertEqual(first['source_home'],source['home'])
        self.assertEqual(second,other)
        self.assertEqual(source['away'],'TSG 1899 Hoffenheim')

    def test_optional_archive_cache(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from v20_gap_open_json import cached_archives
        with TemporaryDirectory() as tmp:
            root=Path(tmp); (root/'v20_data').mkdir()
            self.assertEqual(cached_archives(root),[])
            (root/'v20_data/open_bundesliga_partial_stage10.json').write_text('{"records": []}')
            self.assertEqual(cached_archives(root),[{'records':[]}])

    def test_persistent_cache_network_failure_and_checksum(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from v20_gap_open_json import acquire
        raw=json.dumps({'matches':[dict(date='2026-08-01',team1='A',team2='B',score={'ft':[2,1]})]}).encode()
        def offline(path): raise OSError('offline')
        with TemporaryDirectory() as tmp:
            root=Path(tmp); cutoff=date(2026,12,15)
            a=acquire(root,'2026-27','en.3',cutoff,lambda p:raw)
            b=acquire(root,'2026-27','en.3',cutoff,offline)
            self.assertEqual(a['records'],b['records']); self.assertEqual(b['acquisition'],'cached')
            self.assertEqual(a['acquisition'],'downloaded')
            (root/'v20_gap_acquisition/raw/2026-27/en.3.json').write_bytes(b'{}')
            with self.assertRaisesRegex(ValueError,'checksum'): acquire(root,'2026-27','en.3',cutoff,offline)

    def test_replay_all_validated_archives_and_isolate_corruption(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from v20_gap_open_json import acquire,restored_archives
        raw=json.dumps({'matches':[dict(date='2026-08-01',team1='A',team2='B',score={'ft':[2,1]})]}).encode()
        with TemporaryDirectory() as tmp:
            root=Path(tmp); cutoff=date(2026,12,15)
            for code in ('en.3','en.4'):
                acquire(root,'2026-27',code,cutoff,lambda _:raw)
            files,errors=restored_archives(root,cutoff)
            self.assertEqual(len(files),2); self.assertEqual(errors,[])
            self.assertTrue(all(f['acquisition']=='restored' for f in files))
            (root/'v20_gap_acquisition/raw/2026-27/en.4.json').write_bytes(b'{}')
            files,errors=restored_archives(root,cutoff)
            self.assertEqual(len(files),1); self.assertEqual(files[0]['records'][0]['league'],'eng.3')
            self.assertEqual(len(errors),1); self.assertIn('checksum',errors[0]['error'])

    def test_refresh_does_not_erase_completed_history(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from v20_gap_open_json import acquire
        def raw(rows): return json.dumps({'matches':rows}).encode()
        first=dict(date='2026-08-01',team1='A',team2='B',score={'ft':[2,1]})
        second=dict(date='2026-08-02',team1='C',team2='D',score={'ft':[1,1]})
        with TemporaryDirectory() as tmp:
            root=Path(tmp); cutoff=date(2026,12,15)
            a=acquire(root,'2026-27','en.3',cutoff,lambda _:raw([first]))
            b=acquire(root,'2026-27','en.3',cutoff,lambda _:raw([second]))
            self.assertEqual(b['records'],a['records'])
            self.assertEqual(b['acquisition'],'cached_regression')
            self.assertEqual(b['missing_from_refresh'],1)
            c=acquire(root,'2026-27','en.3',cutoff,lambda _:raw([first,second]))
            self.assertEqual(len(c['records']),2)
            self.assertEqual(c['acquisition'],'downloaded')
