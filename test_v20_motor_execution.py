import unittest
from unittest.mock import Mock, patch
from v20_motor_execution import vector, execute

class MotorExecutionTests(unittest.TestCase):
    def test_vector(self):
        self.assertEqual(len(vector([.9,.8,.7,.6,.5,.4])),6)
    def test_bad_vector(self):
        for v in ([.1,.2,.3,.4,.5,.6],[float('nan')]*6,[2]*6,[.5]):
            with self.assertRaises(ValueError): vector(v)
    def test_no_data(self):
        gate=Mock(); gate.get.return_value={'fixture':{'ev':'A','dep':'B'},'history':[]}
        with patch('v20_motor_execution.run_match') as olympus:
            r=execute(gate,'id',90); olympus.assert_not_called()
        self.assertFalse(r['production']); self.assertIn('DATA',r['unavailable']); self.assertEqual(r['predictions'],{})
    def test_real_math_on_shared_input(self):
        from v20_replay import adapter
        from datetime import datetime,timedelta,timezone
        t=datetime(2026,1,1,tzinfo=timezone.utc)
        rows=[dict(lig='L',ev='A' if i%2==0 else 'B',dep='B' if i%2==0 else 'A',tarih=(t+timedelta(days=i)).isoformat(),ev_gol=i%3,dep_gol=1) for i in range(40)]
        f=dict(lig='L',ev='A',dep='B',tarih=(t+timedelta(days=42)).isoformat())
        gate=Mock(); gate.get.return_value=dict(fixture=f,history=rows,olympus_fixture=adapter(f,False),olympus_history=[adapter(r) for r in rows])
        r=execute(gate,'id',90); self.assertIn('ZEUS X',r['predictions']); self.assertIn('ATLAS X',r['predictions']); self.assertTrue(all(not p['publish'] for p in r['predictions'].values())); self.assertIsNone(r['predictions']['ATLAS X']['score'])

    def test_engine_fault_isolation(self):
        gate=Mock(); rows=[{'ev':'A','dep':'B'}]*30
        gate.get.return_value=dict(fixture={'ev':'A','dep':'B'},history=rows,olympus_history=[],olympus_fixture={})
        good=[.9,.8,.7,.6,.5,.4]
        with patch('v20_motor_execution.run_match',side_effect=RuntimeError('offline')), patch('v20_motor_execution.mm.pusula',side_effect=ValueError('bad')), patch('v20_motor_execution.mm.atlas',return_value=good), patch('v20_motor_execution.mm.tempo',return_value=good), patch('v20_motor_execution.mm.radar',side_effect=RuntimeError('bad')):
            r=execute(gate,'id',180)
        self.assertEqual(set(r['predictions']),{'ATLAS X','TEMPO X','MATRIX X','MERSIN'})
        self.assertEqual(r['unavailable']['OLYMPUS'],'ENGINE_ERROR:RuntimeError')
        self.assertEqual(r['unavailable']['PUSULA X'],'ENGINE_ERROR:ValueError')
        self.assertIsNone(r['radar'])
        self.assertTrue(all(not p['publish'] for p in r['predictions'].values()))

    def test_invalid_vector_isolated(self):
        gate=Mock(); rows=[{'ev':'A','dep':'B'}]*30
        gate.get.return_value=dict(fixture={'ev':'A','dep':'B'},history=rows,olympus_history=[],olympus_fixture={})
        good=[.9,.8,.7,.6,.5,.4]
        with patch('v20_motor_execution.run_match',return_value={'errors':{},'predictions':{}}), patch('v20_motor_execution.mm.pusula',return_value=[float('nan')]*6), patch('v20_motor_execution.mm.atlas',return_value=good), patch('v20_motor_execution.mm.tempo',return_value=good), patch('v20_motor_execution.mm.radar',return_value=None):
            r=execute(gate,'id',180)
        self.assertNotIn('PUSULA X',r['predictions'])
        self.assertIn('MATRIX X',r['predictions'])
        self.assertIn('MERSIN',r['predictions'])

    def test_report_continues_after_fixture_failure(self):
        from v20_motor_execution import summarize
        gate=Mock(fixtures={'a':{},'b':{}})
        good={'predictions':{'ATLAS X':{}},'unavailable':{},'radar':None}
        with patch('v20_motor_execution.execute',side_effect=[ValueError(),good]*3):
            report=summarize(gate)
        for days in ('90','150','180'):
            self.assertEqual(report[days]['fixtures'],2)
            self.assertEqual(report[days]['engine_outputs'],{'ATLAS X':1})
            self.assertEqual(report[days]['unavailable'],{'FIXTURE_ERROR':1})
            self.assertEqual(report[days]['fixture_errors'],{'a':'INPUT_OR_EXECUTION_ERROR:ValueError'})

    def test_probability_type_validation(self):
        for bad in (True, False, "0.8", 10**1000):
            with self.subTest(bad=type(bad)):
                with self.assertRaises(ValueError): vector([bad,.8,.7,.6,.5,.4])

    def test_score_validation_and_engine_isolation(self):
        from v20_motor_execution import score_vector, LINES
        for bad in ("10", [1], [1,2,3], [True,0], [-1,2], [1.0,2], None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError): score_vector(bad)
        self.assertEqual(score_vector((2,1)),[2,1])
        gate=Mock(); rows=[{'ev':'A','dep':'B'}]*30
        gate.get.return_value=dict(fixture={'ev':'A','dep':'B'},history=rows,olympus_history=[],olympus_fixture={})
        good=[.9,.8,.7,.6,.5,.4]
        prob=dict(zip(LINES,good))
        olympus={'errors':{},'predictions':{'ZEUS X':{'probabilities':prob,'score':'21'},'ATHENA X':{'probabilities':prob,'score':(2,1)}}}
        with patch('v20_motor_execution.run_match',return_value=olympus), patch('v20_motor_execution.mm.pusula',return_value=good), patch('v20_motor_execution.mm.atlas',return_value=good), patch('v20_motor_execution.mm.tempo',return_value=good), patch('v20_motor_execution.mm.radar',return_value=None):
            r=execute(gate,'id',180)
        self.assertIn('ZEUS X',r['predictions'])
        self.assertNotIn('ZEUS X',r['unavailable'])
        self.assertIsNone(r['predictions']['ATHENA X']['score'])
        self.assertIn('PUSULA X',r['predictions'])
        self.assertTrue(all(not p['publish'] for p in r['predictions'].values()))
