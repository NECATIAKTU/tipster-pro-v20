import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from v20_ingest_commit import commit
from v20_ingest_restore import validate,restore
from v20_fixture_staging import ALLOWED_LEAGUES, LEAGUES
from test_v20_ingest_preview import TransferTests

class RecoveryTransferTests(unittest.TestCase):
    def test_all_recovery_leagues_roundtrip(self):
        t=TransferTests(); t.setUp()
        for league in set(ALLOWED_LEAGUES)-set(LEAGUES):
            with self.subTest(league=league), TemporaryDirectory() as tmp:
                root=Path(tmp); dest=root/'restore'; dest.mkdir()
                f=t.report('fixtures',[dict(t.f,league=league)])
                r=t.report('matches',[dict(t.r,lig=league)])
                f['leagues'][0]['league']=r['leagues'][0]['league']=league
                data=commit(root,f,r,[],t.bank,t.now)
                self.assertEqual(len(data['records']),2)
                self.assertEqual(data['promoted'],0)
                self.assertTrue(data['publication_blocked'])
                self.assertEqual(restore(root/'ingest_review_bank.json',dest),2)
                self.assertEqual(validate(data),data)
    def test_unknown_scope_still_rejected(self):
        t=TransferTests(); t.setUp()
        f=t.report('fixtures',[dict(t.f,league='unknown.1')]); f['leagues'][0]['league']='unknown.1'
        with TemporaryDirectory() as tmp, self.assertRaises(ValueError):
            commit(Path(tmp),f,t.report('matches',[t.r]),[],t.bank,t.now)
