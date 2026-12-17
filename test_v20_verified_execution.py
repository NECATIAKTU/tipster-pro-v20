import unittest
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime,timezone,timedelta
from unittest.mock import patch
from v20_verified_execution import overlay,execute
from v20_ingest_commit import payload_hash
from test_v20_verified_history import VerifiedHistoryTests
from v20_kabul import normalize

class VerifiedExecutionTests(unittest.TestCase):
    def setUp(self):
        self.f=VerifiedHistoryTests(); self.f.setUp(); self.now=self.f.now
        self.row=normalize(self.f.r,'ESPN')
    def candidate(self,base,rows):
        return dict(base_sha256=payload_hash(base),sha256=payload_hash(rows),records=rows,verified_additions=[{}],production=False,publication_blocked=True,live_verified=False)
    def test_overlay(self):
        self.assertEqual(overlay([],self.candidate([],[self.row]),self.now),([self.row],1,0))
    def test_defer(self):
        self.assertEqual(overlay([],self.candidate([],[self.row]),self.now-timedelta(days=2)),([],0,1))
    def test_base_change(self):
        with self.assertRaises(ValueError): overlay([self.row],self.candidate([self.row],[]),self.now)
    def test_digest(self):
        c=self.candidate([],[self.row]); c['sha256']='bad'
        with self.assertRaises(ValueError): overlay([],c,self.now)
    def test_actual_integration(self):
        data={'history.json':[],'team_stage5.json':{'as_of':self.now.isoformat()}}
        with patch('v20_verified_execution.load_snapshot',return_value=({'run_id':'test'},data)),patch('v20_verified_execution.calculate_data',return_value={'production':False}) as calc:
            result=execute('x',{},self.f.review(),self.f.bank,self.now,self.f.get)
        self.assertEqual(result['verified_history_added'],1);self.assertEqual(calc.call_args.args[1]['history.json'],[self.row]);self.assertEqual(data['history.json'],[])
    def test_persist_verified_audit(self):
        data={'history.json':[],'team_stage5.json':{'as_of':self.now.isoformat()}}
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'audit.json'
            with patch('v20_verified_execution.load_snapshot',return_value=({'run_id':'test'},data)),patch('v20_verified_execution.calculate_data',return_value={'production':False}):
                result=execute('x',{},self.f.review(),self.f.bank,self.now,self.f.get,audit_path=path)
            audit=json.loads(path.read_text())
            self.assertEqual(audit['used_history_sha256'],result['history_sha256'])
            self.assertEqual(audit['candidate']['records'],[self.row])
            self.assertFalse(audit['live_verified']); self.assertTrue(audit['publication_blocked'])
            def fail(url): raise OSError('DNS')
            previous=path.read_bytes()
            with patch('v20_verified_execution.load_snapshot',return_value=({'run_id':'test'},data)):
                with self.assertRaises(ValueError): execute('x',{},self.f.review(),self.f.bank,self.now,fail,audit_path=path)
            self.assertEqual(path.read_bytes(),previous)
    def test_failed_provider(self):
        data={'history.json':[],'team_stage5.json':{'as_of':self.now.isoformat()}}
        def fail(url): raise OSError('DNS')
        with patch('v20_verified_execution.load_snapshot',return_value=({'run_id':'test'},data)),patch('v20_verified_execution.calculate_data') as calc:
            with self.assertRaises(ValueError): execute('x',{},self.f.review(),self.f.bank,self.now,fail)
            calc.assert_not_called()
if __name__=='__main__': unittest.main()
