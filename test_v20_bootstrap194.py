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

@unittest.skipUnless(shutil.which('bash'), 'Bash workflow prerequisite check')
class BootstrapWorkflow194Tests(unittest.TestCase):
    def test_explicit_first_install_inputs(self):
        path=Path(__file__).resolve().parent/'.github/workflows/v20-offline.yml'
        section=path.read_text().split('- name: Validate current execution prerequisites',1)[1].split('      - run: python v20_security.py',1)[0]
        body=section.split('        run: |\n',1)[1]
        script='\n'.join(line[10:] for line in body.splitlines() if line.strip())
        base={**os.environ,'CURRENT':'true','BRANCH':'true','BOOTSTRAP':'true','HADES_FEED':'true','PRIOR':'','RESTORE_CURRENT':'false','FIXTURES':'false','HISTORY':'false','BINDING':'false','EXPANDED':'false','OWNER_REVIEW':'','DAILY_FEED':'false','OWNER_FEED':'false'}
        for edits,ok in (({},True),({'FIXTURES':'true'},False),({'HISTORY':'true'},False),({'EXPANDED':'true'},False),({'HADES_FEED':'false'},False),({'BOOTSTRAP':'false'},True)):
            with self.subTest(edits=edits):
                result=subprocess.run(['bash','-e','-c',script],env={**base,**edits},capture_output=True,text=True)
                self.assertEqual(result.returncode==0,ok,result.stderr)
