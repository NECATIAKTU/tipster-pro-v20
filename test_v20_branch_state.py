import os, subprocess, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import test_v20_durable_state as fixtures
from v20_durable_state import make_state,commit_checkpoint
from v20_branch_state import publish,fetch_state,remote_head,REF

class BranchTests(unittest.TestCase):
    def test_branch_roundtrip_and_bootstrap(self):
        f=fixtures.StateTests(); f.setUp()
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); remote=root/'remote.git'; work=root/'work'; work.mkdir()
            subprocess.run(['git','init','--bare',str(remote)],check=True,capture_output=True)
            subprocess.run(['git','init',str(work)],check=True,capture_output=True)
            old=Path.cwd()
            try:
                os.chdir(work)
                for k,v in [('user.name','test'),('user.email','test@example.invalid')]: subprocess.run(['git','config',k,v],check=True)
                src=root/'source.json'; state=make_state(f.review,f.receipt); commit_checkpoint(src,state)
                with self.assertRaises(ValueError): publish(str(remote),src)
                oid=publish(str(remote),src,True)
                self.assertEqual(remote_head(str(remote)),oid)
                self.assertEqual(fetch_state(str(remote),oid,root/'restore.json'),state)
                self.assertEqual(publish(str(remote),src,expected_parent=oid),oid)
                with self.assertRaisesRegex(ValueError,"changed since calculation"):
                    publish(str(remote),src,expected_parent="0"*40)
                self.assertEqual(remote_head(str(remote)),oid)
                with self.assertRaises(ValueError): publish(str(remote),src,True)
                self.assertEqual(subprocess.check_output(['git','--git-dir',str(remote),'for-each-ref','--format=%(refname)'],text=True).strip(),REF)
            finally: os.chdir(old)
