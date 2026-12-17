import unittest
from v20_workflow_restore import choose_artifact, resolve

def artifact(i, expired=False):
    return dict(name='v20-durable-state',id=i,created_at=f'2026-12-{i:02d}T00:00:00Z',expired=expired,workflow_run={'id':i})

class RestoreTests(unittest.TestCase):
    def test_latest_across_pages(self):
        self.assertEqual(choose_artifact([{'artifacts':[artifact(1)]},{'artifacts':[artifact(2)]}]),'2')
    def test_no_fallback(self):
        with self.assertRaises(ValueError): choose_artifact([{'artifacts':[artifact(1),artifact(2,True)]}])
    def test_missing(self):
        with self.assertRaises(ValueError): choose_artifact([{'artifacts':[]}])
    def test_auto(self):
        self.assertEqual(resolve({'AUTO':'true','CURRENT':'true'},lambda:[{'artifacts':[artifact(2)]}]),('2',True))
    def test_conflict(self):
        with self.assertRaises(ValueError): resolve({'AUTO':'true','CURRENT':'true','PRIOR':'1'},lambda:[])
    def test_manual(self):
        self.assertEqual(resolve({'PRIOR':'123','RESTORE':'true'},lambda:[]),('123',True))
