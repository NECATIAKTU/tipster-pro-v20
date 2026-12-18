"""Fast negative/positive contract checks for the publication boundary."""
import json, tempfile, unittest
from pathlib import Path
from datetime import datetime, timezone, timedelta
from unittest.mock import patch
import v20_pages195 as m

class Pages195Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.dest=self.root/'out'
        self.now=datetime(2026,12,17,1,42,tzinfo=timezone.utc)
        self.feed={'as_of':self.now.isoformat(),'valid_until':(self.now+timedelta(days=1)).isoformat(),'fixture_count':0,'receipt_sha256':'a'*64,'production':False,'publication_blocked':True}
        self.state=self.root/'state.json'; self.state.write_text('{}')
        self.source=self.root/'feed.json'; self.source.write_text(json.dumps(self.feed))
        for rel in m.FILES:
            f=self.root/rel; f.parent.mkdir(parents=True,exist_ok=True); f.write_text('{}')
        (self.root/'v20_data/live180.json').write_text('{"connected":false,"predictions":[]}')
        # Trusted calculation and legacy archive guard tested separately by existing suite; here isolate staging.
        for name,value in [('guard',None),('load_state',{'receipt':{}}),('verify_calculation',{}),('build_panel',self.feed)]:
            p=patch.object(m,name,return_value=value); p.start(); self.addCleanup(p.stop)
    def runstage(self, now=None):
        return m.stage(self.state,self.source,self.dest,now or self.now,self.root)
    def test_exact_allowlist_and_no_state_or_proof(self):
        extra=self.root/'v20_data/rehearsal194'; extra.mkdir(); (extra/'source_run.log').write_text('secret')
        (self.root/'v20_data/current_state.json').write_text('secret')
        r=self.runstage(); self.assertEqual(set(str(p.relative_to(self.dest)) for p in self.dest.rglob('*') if p.is_file()),set(m.FILES)|{m.FEED,'.nojekyll'})
        self.assertEqual(r['files'],78); self.assertFalse(r['production']); self.assertTrue(r['publication_blocked'])
    def test_expired(self):
        with self.assertRaisesRegex(ValueError,'stale'): self.runstage(self.now+timedelta(days=1))
        self.assertFalse(self.dest.exists())
    def test_future(self):
        with self.assertRaisesRegex(ValueError,'stale'): self.runstage(self.now-timedelta(seconds=1))
    def test_mismatch(self):
        self.source.write_text(json.dumps(dict(self.feed,fixture_count=1)))
        with self.assertRaisesRegex(ValueError,'differs'): self.runstage()
    def test_symlink_asset(self):
        f=self.root/'index.html'; f.unlink(); f.symlink_to(self.state)
        with self.assertRaisesRegex(ValueError,'unsafe'): self.runstage()
    def test_no_overwrite(self):
        self.dest.mkdir(); (self.dest/'keep').write_text('saved')
        with self.assertRaisesRegex(ValueError,'must not exist'): self.runstage()
        self.assertEqual((self.dest/'keep').read_text(),'saved')
    def test_no_live_switch(self):
        (self.root/'v20_data/live180.json').write_text('{"connected":true,"predictions":[]}')
        with self.assertRaisesRegex(ValueError,'live data'): self.runstage()
    def test_missing_asset(self):
        (self.root/'v20_power172.html').unlink()
        with self.assertRaisesRegex(ValueError,'Missing'): self.runstage()

if __name__=='__main__':unittest.main()
