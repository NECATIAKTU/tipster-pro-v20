import tempfile,unittest,zipfile,json,hashlib
from pathlib import Path
from v20_snapshot_reader import load_snapshot,motor_inputs_from_snapshot
class SnapshotReaderTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.p=Path(t.name)/'s.zip'
        self.data={'history.json':[], 'team_stage5.json':{'as_of':'2026-12-01T00:00:00Z','rows':[]}, 'dvm_stage3.json':{'as_of':'2026-12-01T00:00:00Z','eligible_fixture_ids':[]}, 'league_stage4.json':{'as_of':'2026-12-01T00:00:00Z','eligible_fixture_ids':[]}}
        self.contracts={'stage':{k:type(v) for k,v in self.data.items()}}
    def build(self, bad=False, live=False, extra=False):
        raw={k:json.dumps(v).encode() for k,v in self.data.items()}
        m=dict(status='OFFLINE_ONLY',production=live,live_verified=False,publication_blocked=True,run_id='test',files={k:hashlib.sha256(v).hexdigest() for k,v in raw.items()})
        if bad: raw['history.json']=b'[1]'
        with zipfile.ZipFile(self.p,'w') as z:
            for k,v in raw.items(): z.writestr(k,v)
            z.writestr('snapshot_manifest.json',json.dumps(m))
            if extra:z.writestr('../extra','x')
    def test_motor_input(self):
        self.build(); m,g=motor_inputs_from_snapshot(self.p,self.contracts); self.assertEqual(len(g.fixtures),0); self.assertFalse(m['production'])
    def test_modified(self):
        self.build(bad=True)
        with self.assertRaises(ValueError):load_snapshot(self.p,self.contracts)
    def test_live_claim(self):
        self.build(live=True)
        with self.assertRaises(ValueError):load_snapshot(self.p,self.contracts)
    def test_extra(self):
        self.build(extra=True)
        with self.assertRaises(ValueError):load_snapshot(self.p,self.contracts)
    def test_mismatch(self):
        self.data['league_stage4.json']['as_of']='2026-12-02T00:00:00Z'; self.build()
        with self.assertRaises(ValueError):motor_inputs_from_snapshot(self.p,self.contracts)
