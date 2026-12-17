import unittest,tempfile,shutil,subprocess
from pathlib import Path
from unittest.mock import Mock
from v20_security import ROOT, verify_archives, guard
from v20_acceptance_runner import run, STEPS
class JointSecurity(unittest.TestCase):
    def test_manifest_cannot_be_emptied(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'v20_archive_manifest.json').write_text('{}')
            with self.assertRaises(RuntimeError): verify_archives(p)
    def test_wrong_repo_before_execution(self):
        execute=Mock()
        with self.assertRaises(RuntimeError): run(check=lambda:guard(env={'GITHUB_ACTIONS':'true','GITHUB_REPOSITORY':'necatiaktu/tipster-pro-v18'}),execute=execute)
        execute.assert_not_called()
    def test_guard_between_stages(self):
        check=Mock(side_effect=[None,None,RuntimeError('changed')]); execute=Mock()
        with self.assertRaises(RuntimeError): run(check=check,execute=execute)
        self.assertEqual(execute.call_count,1)
    def test_failed_stage_stops_chain(self):
        check=Mock(); execute=Mock(side_effect=subprocess.CalledProcessError(1,'test'))
        with self.assertRaises(subprocess.CalledProcessError): run(check=check,execute=execute)
        self.assertEqual(execute.call_count,1); self.assertEqual(check.call_count,3)
    def test_successful_chain(self):
        check=Mock(); execute=Mock();run(check=check,execute=execute)
        self.assertEqual(execute.call_count,len(STEPS));self.assertEqual(check.call_count,1+2*len(STEPS))
