"""Offline acceptance guard; never enables production."""
import hashlib, json, os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
EXPECTED_REPO='necatiaktu/tipster-pro-v20'
MANIFEST_SHA256='64ffd2e322a8ef3317891c1297afbeecf77f80a9e14a1557ecea8c876f3ba830'
RESEARCH_WORKFLOWS={'.github/workflows/v20-archive-research.yml': '4fea759b8f0e6596b4ec2e8e0ae3209151c642ba4cf09abf0dccd45d1e08f941', '.github/workflows/v20-open-archive.yml': '96496dd62f42bc45be00351ea5ee7b4257292c4d4ed8f3919f5bb9ad3b3588b1', '.github/workflows/v20-openplay-research.yml': '34cd4624386f4a65dd6ff50025dfc786d1a4023d1d6f4c9832bdf5b97ca5d5f8'}
RESEARCH_WORKFLOWS['.github/workflows/v20-gap-acquisition.yml'] = 'd80dfa1ce76af56faaf87fe787dee4d1b8df0c5acad1f690d89eee635b3e3409'

# Reviewed read-only research workflows and explicit archive-only workflow, pinned byte-for-byte.
RESEARCH_WORKFLOWS['.github/workflows/v20-statsbomb-research.yml'] = 'cbadd69c3735a5a413500419edc4bf4a002304f30bffdb85f9079b5b7c3537f5'
RESEARCH_WORKFLOWS['.github/workflows/v20-source-connectivity.yml'] = 'ece96e669637cfb29f01d1e18b0729a803f55499894f49c1e756f86656fe81c4'
RESEARCH_WORKFLOWS['.github/workflows/v20-global-data-hub.yml'] = 'afb90f55d3a2efc5010f1c09f3d7fdc43c32269314295721a2c31ffb01d033d5'
RESEARCH_WORKFLOWS['.github/workflows/v20-hub-source-review.yml'] = 'd9d760c4193a2a7bbb4389cb43b7cdf4ee151008c25efb5caf79b3fbb2251b95'
RESEARCH_WORKFLOWS['.github/workflows/v20-daily-coupon-archive.yml'] = 'f24a7cebe7af5005c62cc25d239c345c1cb27959b8d33e72b5a3c5cc2bb2208e'
RESEARCH_WORKFLOWS['.github/workflows/v20-verified-results.yml'] = 'e3fdff78e42c6e9022a653028ed45c6912a2671e496758440a5926d0dbd810dd'
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def validate_repository(env):
    if env.get('GITHUB_ACTIONS')=='true' and env.get('GITHUB_REPOSITORY','').lower()!=EXPECTED_REPO:
        raise RuntimeError('Wrong repository: V20 workflow blocked')
def verify_archives(root=ROOT):
    manifest_path=root/'v20_archive_manifest.json'
    if manifest_path.is_symlink() or not manifest_path.is_file() or digest(manifest_path)!=MANIFEST_SHA256:
        raise RuntimeError('Legacy archive manifest changed or missing')
    manifest=json.loads(manifest_path.read_text())
    for rel,expected in manifest.items():
        raw=root/rel
        if any(parent.is_symlink() for parent in (raw,*raw.parents) if parent!=root and parent.is_relative_to(root)):
            raise RuntimeError('Legacy archive symlink: '+rel)
        p=raw.resolve()
        if not p.is_relative_to(root.resolve()) or not p.is_file() or digest(p)!=expected:
            raise RuntimeError('Legacy archive missing or changed: '+rel)
    return len(manifest)
def verify_workflows(root=ROOT):
    active={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and '/.github/workflows/' in '/'+p.relative_to(root).as_posix()}
    if active!={'.github/workflows/v20-offline.yml', *RESEARCH_WORKFLOWS}: raise RuntimeError('Unexpected active workflow: '+str(active))
    for rel, expected in RESEARCH_WORKFLOWS.items():
        p=root/rel
        if any(q.is_symlink() for q in (p,p.parent,p.parent.parent)) or digest(p)!=expected:
            raise RuntimeError('Research workflow changed: '+rel)
def guard(root=ROOT, env=None):
    validate_repository(os.environ if env is None else env)
    verify_workflows(root)
    return verify_archives(root)
def main():
    print('Legacy archives verified:',guard())
if __name__=='__main__': main()
