import copy,json,tempfile,unittest,os,shutil,subprocess
from datetime import timedelta
from pathlib import Path
from v20_current_execution import initial_review194
from v20_ingest_commit import NAME,payload_hash
from v20_kabul import read,utc

class Bootstrap194Tests(unittest.TestCase):
    def setUp(self):
        self.seed=read('v20_data/verified_review192.json')
        self.now=utc(self.seed['checked_at'])+timedelta(minutes=1)
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
        self.root=Path(self.t.name)
        self.seed_path=self.root/'verified_review192.json'
        self.seed_path.write_text(json.dumps(self.seed))
    def test_fresh_seed_only_no_write(self):
        r=initial_review194(self.root,self.now)
        self.assertEqual(r['records'],[]);self.assertEqual(r['sha256'],payload_hash([]))
        self.assertFalse((self.root/NAME).exists())
        self.assertEqual(json.loads(self.seed_path.read_text()),self.seed)
    def test_existing_state_or_review_protected(self):
        for name in [NAME,'current_state.json','external.json']:
            path=self.root/name;path.write_bytes(b'existing')
            with self.assertRaises(ValueError):initial_review194(self.root,self.now,state_out=self.root/'external.json')
            self.assertEqual(path.read_bytes(),b'existing');path.unlink()
    def test_stale_and_future_seed_blocked(self):
        for now in (self.now-timedelta(days=1),self.now+timedelta(days=8)):
            with self.assertRaises(ValueError):initial_review194(self.root,now)
    def test_missing_and_invalid_seed_rejected(self):
        bad=copy.deepcopy(self.seed);bad['records'].pop()
        self.seed_path.write_text(json.dumps(bad))
        with self.assertRaises(ValueError):initial_review194(self.root,self.now)
        self.seed_path.unlink()
        with self.assertRaises(ValueError):initial_review194(self.root,self.now)
    def test_dangling_symlink_protected(self):
        (self.root/NAME).symlink_to(self.root/'absent')
        with self.assertRaises(ValueError):initial_review194(self.root,self.now)

class BootstrapWorkflow202Tests(unittest.TestCase):
    def test_no_manual_inputs(self):
        import yaml
        path=Path(__file__).resolve().parent/'.github/workflows/v20-offline.yml'
        doc=yaml.load(path.read_text(),Loader=yaml.BaseLoader)
        self.assertEqual(doc['on'],{'workflow_dispatch':''})
        self.assertNotIn('inputs.',path.read_text())
        self.assertEqual(set(doc['jobs']),{'test','persist-state','prepare-readonly-pages','deploy-readonly-pages'})

    def test_first_install_and_restore(self):
        from v20_auto_install import select_mode
        self.assertEqual(select_mode(None,[{'artifacts':[]}]),'bootstrap')
        self.assertEqual(select_mode('a'*40,[]),'restore')
        for pages in ([],None,[{'artifacts':[{'name':'v20-durable-state','expired':True}]}]):
            with self.assertRaises(ValueError):
                select_mode(None,pages)
        with self.assertRaises(ValueError):
            select_mode('bad',[])

    def test_branch_and_bootstrap_paths(self):
        s=(Path(__file__).resolve().parent/'.github/workflows/v20-offline.yml').read_text()
        self.assertIn('python v20_auto_install.py',s)
        self.assertIn('[[ "$parent" == "$STATE_PARENT" ]]',s)
        self.assertIn('--previous-state "$RUNNER_TEMP/v20-branch-state.json"',s)
        self.assertIn('--bootstrap-hades194 --state-out',s)
        self.assertIn('--expected-parent "$STATE_PARENT"',s)
        self.assertIn('--bootstrap',s)
