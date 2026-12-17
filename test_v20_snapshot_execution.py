import unittest
from unittest.mock import patch, Mock
from v20_snapshot_execution import calculate

class SnapshotExecutionTests(unittest.TestCase):
    def test_empty(self):
        from datetime import datetime, timezone
        gate=Mock(fixtures={}); gate.now=datetime(2026,12,1,tzinfo=timezone.utc)
        with patch('v20_snapshot_execution.load_snapshot',return_value=({'run_id':'abc'},dict.fromkeys(('history.json','team_stage5.json','dvm_stage3.json','league_stage4.json')))), patch('v20_snapshot_execution.MotorInputs',return_value=gate), patch('v20_snapshot_execution.verify_archives'), patch('v20_snapshot_execution.read',return_value=[]):
            r=calculate('x',{},180)
        self.assertEqual(r['special_groups']['TOP_ELIT'],[]); self.assertEqual(r['rows'],[]); self.assertTrue(r['publication_blocked']); self.assertFalse(r['production'])
    def test_invalid_window(self):
        with self.assertRaises(ValueError): calculate('x',{},99)
    def test_publish_rejected(self):
        gate=Mock(fixtures={'a':{}}); gate.get.return_value={'fixture':{},'history':[]}
        with patch('v20_snapshot_execution.load_snapshot',return_value=({'run_id':'a'},dict.fromkeys(('history.json','team_stage5.json','dvm_stage3.json','league_stage4.json')))), patch('v20_snapshot_execution.MotorInputs',return_value=gate), patch('v20_snapshot_execution.verify_archives'), patch('v20_snapshot_execution.read',return_value=[]), patch('v20_snapshot_execution.labs',return_value={'predictions':{'X':{'publish':True}},'unavailable':{}}), patch('v20_snapshot_execution.legacy',return_value={'predictions':{},'unavailable':{}}), patch('v20_snapshot_execution.aslan',return_value={'status':'COUNTRY_FILTER'}):
            with self.assertRaises(ValueError): calculate('x',{},180)
    def test_fixture_and_optional_failure_isolation(self):
        from datetime import datetime, timezone
        from v20_snapshot_execution import calculate_data
        fixture={'ev':'A','dep':'B'}
        gate=Mock(fixtures={'a':fixture,'b':fixture}); gate.now=datetime(2026,12,1,tzinfo=timezone.utc)
        gate.get.side_effect=[ValueError('bad input'),{'fixture':fixture,'history':[]}]
        with patch('v20_snapshot_execution.MotorInputs',return_value=gate), patch('v20_snapshot_execution.verify_archives'), patch('v20_snapshot_execution.read',return_value=[]), patch('v20_snapshot_execution.labs',side_effect=RuntimeError()), patch('v20_snapshot_execution.legacy',return_value={'predictions':{'X':{'publish':False}},'unavailable':{}}), patch('v20_snapshot_execution.aslan',side_effect=RuntimeError()), patch('v20_snapshot_execution.candidates',side_effect=RuntimeError()), patch('v20_snapshot_execution.pusula_review',side_effect=RuntimeError()):
            r=calculate_data({'run_id':'a'},dict.fromkeys(('history.json','team_stage5.json','dvm_stage3.json','league_stage4.json')),180)
        self.assertEqual(r['rows'][0]['unavailable']['input'],'INPUT_ERROR:ValueError')
        self.assertEqual(r['counts'],{'X':1})
        self.assertEqual(r['rows'][1]['unavailable']['special'],'ENGINE_ERROR:RuntimeError')
        self.assertTrue(r['publication_blocked'])

    def test_special_report_failures_keep_motor_outputs(self):
        from datetime import datetime, timezone
        from v20_snapshot_execution import calculate_data
        fixture={'ev':'A','dep':'B'}
        gate=Mock(fixtures={'a':fixture}); gate.now=datetime(2026,12,1,tzinfo=timezone.utc)
        gate.get.return_value={'fixture':fixture,'history':[]}
        data=dict.fromkeys(('history.json','team_stage5.json','dvm_stage3.json','league_stage4.json'))
        for failing in ('calibration','groups'):
            with self.subTest(failing=failing), patch('v20_snapshot_execution.MotorInputs',return_value=gate), patch('v20_snapshot_execution.verify_archives'), patch('v20_snapshot_execution.read',return_value=[]), patch('v20_snapshot_execution.labs',return_value={'predictions':{'X':{'publish':False}},'unavailable':{}}), patch('v20_snapshot_execution.legacy',return_value={'predictions':{},'unavailable':{}}), patch('v20_snapshot_execution.aslan',return_value={'status':'NO_DATA'}), patch('v20_snapshot_execution.candidates',return_value=[]) as candidate, patch('v20_snapshot_execution.pusula_review',return_value=None), patch('v20_snapshot_execution.'+failing,side_effect=RuntimeError()):
                r=calculate_data({'run_id':'a'},data,180)
                self.assertEqual(r['counts'],{'X':1})
                self.assertEqual(r['special_errors'][failing],'ENGINE_ERROR:RuntimeError')
                self.assertEqual(r['special_groups']['TOP_ELIT'],[])
                self.assertTrue(r['publication_blocked'])
                if failing=='calibration': candidate.assert_not_called()

    def test_malformed_motor_outputs_are_isolated(self):
        from datetime import datetime, timezone
        from v20_snapshot_execution import calculate_data
        gate=Mock(fixtures={'a':{}}); gate.now=datetime(2026,12,1,tzinfo=timezone.utc)
        gate.get.return_value={'fixture':{},'history':[]}
        data=dict.fromkeys(('history.json','team_stage5.json','dvm_stage3.json','league_stage4.json'))
        for bad in (None, {}, {'predictions': [], 'unavailable': {}}, {'predictions': {'A': None}, 'unavailable': {}}):
            with self.subTest(bad=bad), patch('v20_snapshot_execution.MotorInputs',return_value=gate), patch('v20_snapshot_execution.verify_archives'), patch('v20_snapshot_execution.read',return_value=[]), patch('v20_snapshot_execution.labs',return_value=bad), patch('v20_snapshot_execution.legacy',return_value={'predictions':{'X':{'publish':False}},'unavailable':{}}), patch('v20_snapshot_execution.aslan',return_value=None), patch('v20_snapshot_execution.candidates',return_value=[]), patch('v20_snapshot_execution.pusula_review',return_value=None):
                r=calculate_data({'run_id':'a'},data,180)
            self.assertEqual(r['counts'],{'X':1})
            self.assertEqual(r['rows'][0]['unavailable']['labs']['execution'],'ENGINE_ERROR:ValueError')
            self.assertEqual(r['rows'][0]['unavailable']['aslan'],'ENGINE_ERROR:ValueError')
            self.assertTrue(r['publication_blocked'])
