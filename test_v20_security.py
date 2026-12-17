import unittest, tempfile, shutil
from pathlib import Path
from v20_security import validate_repository, verify_archives, verify_workflows, ROOT
class SecurityTests(unittest.TestCase):
 def test_local(self): validate_repository({})
 def test_correct_repo(self): validate_repository({'GITHUB_ACTIONS':'true','GITHUB_REPOSITORY':'necatiaktu/tipster-pro-v20'})
 def test_wrong_repo(self):
  for repo in ('necatiaktu/tipster-pro-v18','necatiaktu/mersin-lab','other/tipster-pro-v20',''):
   with self.assertRaises(RuntimeError): validate_repository({'GITHUB_ACTIONS':'true','GITHUB_REPOSITORY':repo})
 def test_archive_integrity(self): self.assertGreater(verify_archives(),0)
 def test_archive_missing(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d); shutil.copy(ROOT/'v20_archive_manifest.json',root)
   with self.assertRaises(RuntimeError): verify_archives(root)
 def test_workflows(self): verify_workflows()

 def test_research_workflow_tampering(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d); shutil.copytree(ROOT/'.github/workflows',root/'.github/workflows')
   p=root/'.github/workflows/v20-openplay-research.yml';p.write_text(p.read_text()+'\n# changed')
   with self.assertRaises(RuntimeError): verify_workflows(root)
 def test_unexpected_workflow(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d); shutil.copytree(ROOT/'.github/workflows',root/'.github/workflows')
   (root/'.github/workflows/unexpected.yml').write_text('unexpected')
   with self.assertRaises(RuntimeError): verify_workflows(root)

 def test_gap_workflow_tampering(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d); shutil.copytree(ROOT/'.github/workflows',root/'.github/workflows')
   p=root/'.github/workflows/v20-gap-acquisition.yml'; p.write_text(p.read_text()+'\n# changed')
   with self.assertRaises(RuntimeError): verify_workflows(root)
