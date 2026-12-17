import unittest
from datetime import datetime, timezone
from v20_special_adapter import groups
class TestSpecialAdapter(unittest.TestCase):
    def setUp(self): self.now=datetime(2026,12,14,tzinfo=timezone.utc)
    def row(self,i,k,p=70): return dict(id=i,cizgi=k,model_yuzdesi=p,kalibrasyon_tahmini=p,elit_puani=p,tarih='2026-12-15T00:00:00Z')
    def test_no_low_or_weak(self): self.assertEqual(groups([self.row('a',1.5),self.row('b',3.5,64)],self.now)['TOP_ELIT'],[])
    def test_discovery_high_only(self): self.assertEqual([r['id'] for r in groups([self.row('a',2.5),self.row('b',3.5)],self.now)['GOL_KESIF']],['b'])
    def test_unique_and_high(self): self.assertEqual([r['cizgi'] for r in groups([self.row('a',2.5),self.row('a',3.5)],self.now)['TOP_ELIT']],[3.5])
    def test_alternative_disjoint(self): self.assertEqual(groups([self.row('a',2.5)],self.now)['FIRSAT'],[])
    def test_expired(self):
        r=self.row('a',3.5); r['tarih']='2026-12-13T00:00:00Z'; self.assertEqual(groups([r],self.now)['TOP_ELIT'],[])

    def test_scan_continues_after_fixture_error(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        from v20_special_adapter import scan
        gate=SimpleNamespace(fixtures={'a':{},'b':{}},now=self.now)
        with patch('v20_special_adapter.candidates',side_effect=[ValueError('bad fixture'),[self.row('b',3.5)]]):
            r=scan(gate,90,{})
        self.assertEqual(r['candidate_matches'],1)
        self.assertEqual(set(r['fixture_errors']),{'a'})
        self.assertEqual([x['id'] for x in r['groups']['GOL_KESIF']],['b'])

    def test_line_failure_preserves_other_candidates(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        from v20_special_adapter import candidates
        f={'ev':'A','dep':'B','lig':'L','tarih':'2026-12-15T00:00:00Z'}
        gate=SimpleNamespace(get=lambda *_: {'fixture':f,'history':[{}]*30})
        teams={n:{'mac':5,'son_maclar':[]} for n in ('A','B')}
        def rank(_,line,stats):
            if line==2.5: raise RuntimeError('failed line')
            r=self.row('a',line)
            if line==4.5: r['elit_puani']=float('nan')
            return r
        errors={}
        with patch('v20_special_adapter.team_stats',return_value=teams), patch('v20_special_adapter.mac_analizi'), patch('v20_special_adapter.checked',return_value={}), patch('v20_special_adapter.rank',side_effect=rank):
            rows=candidates(gate,'a',90,{},errors)
        self.assertEqual([r['cizgi'] for r in rows],[3.5,5.5,6.5])
        self.assertEqual(errors,{'2.5':'RuntimeError','4.5':'ValueError'})
        self.assertTrue(all(r['publish'] is False and r['locked'] is False for r in rows))

    def test_malformed_rows_do_not_stop_valid_candidates(self):
        errors={}
        bad=self.row('broken',3.5); bad['elit_puani']=float('nan')
        result=groups([None,bad,self.row('good',4.5)],self.now,errors)
        self.assertEqual(set(errors),{'0','1'})
        self.assertEqual([r['id'] for r in result['GOL_KESIF']],['good'])

    def test_scan_excludes_invalid_rows_from_counts(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        from v20_special_adapter import scan
        gate=SimpleNamespace(fixtures={'a':{}},now=self.now)
        with patch('v20_special_adapter.candidates',return_value=[{},self.row('good',3.5)]):
            result=scan(gate,90,{})
        self.assertEqual(result['candidate_lines'],1)
        self.assertEqual(result['candidate_matches'],1)
        self.assertEqual(set(result['row_errors']),{'0'})
