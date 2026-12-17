import unittest
from unittest.mock import patch
from datetime import datetime, timezone, timedelta
import motor_ulke_filtresi as scope
from olympus_lab import engine_manager, archive, top_lists

class CountryIsolation(unittest.TestCase):
    def test_each_country_has_one_owner(self):
        countries=[c for cs in scope.DAGILIM.values() for c in cs]
        self.assertEqual(len(countries),47)
        self.assertEqual(len(set(countries)),47)
        for motor, cs in scope.DAGILIM.items():
            for c in cs:
                for other in scope.DAGILIM:
                    self.assertEqual(scope.izin_var(other,c+'.1'),other==motor)
    def test_unknown_and_invalid(self):
        for motor in ('RADAR X','UNKNOWN'):
            self.assertFalse(scope.izin_var(motor,'eng.1'))
        for lig in ('eng','eng.', 'eng.1/esp.1',None,'uefa.champions'):
            self.assertIsNone(scope.sahip(lig))
    def test_conflict(self):
        with patch.object(scope,'DAGILIM',{'A':['eng'],'B':['eng'],'C':['fra']}):
            self.assertIsNone(scope.sahip('eng.1'))
            self.assertTrue(scope.izin_var('C','fra.1'))
    def test_mix_and_owner_only_are_exposed(self):
        from contextlib import ExitStack
        with ExitStack() as stack:
            stack.enter_context(patch.object(engine_manager,'build_features',return_value={}))
            stack.enter_context(patch.object(engine_manager,'check_prediction',return_value=True))
            for name,model in engine_manager.BASE_MODELS.items():
                stack.enter_context(patch.object(model,'calculate',return_value={'engine':name}))
            chaos=stack.enter_context(patch.object(engine_manager.chaos_x,'calculate',return_value={'engine':'CHAOS X'}))
            for league, expected in [('fra.1',{'ZEUS X','CHAOS X'}),('eng.1',{'CHAOS X'})]:
                r=engine_manager.run_match([],{'league':league},scoped=True)
                self.assertEqual(set(r['predictions']),expected)
                self.assertTrue(r['complete'])
                self.assertEqual(set(chaos.call_args.kwargs['predictions']),set(engine_manager.BASE_MODELS))
            self.assertEqual(engine_manager.run_match([],{'league':'xyz.1'},scoped=True)['status'],'OUT_OF_SCOPE')
    def test_mix_permission(self):
        for motor in ('CHAOS X','MERSIN'):
            for countries in scope.DAGILIM.values():
                for c in countries:
                    self.assertTrue(scope.izin_var(motor,c+'.1'))
            self.assertFalse(scope.izin_var(motor,'xyz.1'))
    def test_archive_guard(self):
        kickoff=(datetime.now(timezone.utc)+timedelta(days=1)).isoformat()
        old={'keep':{'untouched':True}}
        result=archive.lock_predictions(old,[{'match':{'league':'eng.1','kickoff':kickoff,'id':'a'},'predictions':{'ZEUS X':{},'CHAOS X':{}}}])
        self.assertEqual(old,{'keep':{'untouched':True}})
        self.assertEqual(result['rejected'],2)
    def test_top_guard(self):
        r=top_lists.build_top_lists({'x':{'engine':'ZEUS X','league':'eng.1'}})
        self.assertTrue(all(not section['predictions'] for section in r['ZEUS X'].values()))
if __name__=='__main__': unittest.main()
