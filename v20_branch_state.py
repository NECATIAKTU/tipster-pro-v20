"""Opt-in durable checkpoint on a dedicated Git ref, never the source branch."""
import os, subprocess, tempfile
from pathlib import Path
from v20_security import EXPECTED_REPO, guard
from v20_durable_state import load_state, commit_checkpoint

REF='refs/heads/v20-data-state'
FILE='current_state.json'

def git(*args, **kwargs):
    return subprocess.check_output(['git',*args],text=True,**kwargs).strip()

def remote_head(remote):
    result=git('ls-remote','--heads',remote,REF)
    if not result: return None
    oid,ref=result.split()
    if ref!=REF or len(oid)!=40 or any(c not in '0123456789abcdef' for c in oid): raise ValueError('Invalid remote state ref')
    return oid

def fetch_state(remote, oid, dest):
    git('fetch','--no-tags',remote,REF)
    if git('rev-parse','FETCH_HEAD')!=oid: raise ValueError('State branch changed during fetch')
    if git('ls-tree','--name-only',oid)!=FILE: raise ValueError('Unexpected state branch contents')
    if not git('ls-tree',oid,FILE).startswith('100644 blob '): raise ValueError('Unsafe state file mode')
    if dest.exists() or dest.is_symlink(): raise ValueError('Restore destination already exists')
    dest.write_text(git('show',f'{oid}:{FILE}')+'\n',encoding='utf-8')
    try: return load_state(dest)
    except Exception:
        dest.unlink(); raise

def publish(remote, source, bootstrap=False, expected_parent=None):
    state=load_state(source)
    oid=remote_head(remote)
    if expected_parent is not None and oid != expected_parent:
        raise ValueError('State branch changed since calculation started')
    if oid is None and not bootstrap: raise ValueError('Missing state branch; explicit bootstrap required')
    if oid is not None and bootstrap: raise ValueError('State branch already exists')
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp)/FILE
        if oid:
            fetch_state(remote,oid,p)
            if not commit_checkpoint(p,state): return oid
        else: commit_checkpoint(p,state)
        env=dict(os.environ,GIT_INDEX_FILE=str(Path(temp)/'index'))
        blob=git('hash-object','-w',str(p))
        git('update-index','--add','--cacheinfo',f'100644,{blob},{FILE}',env=env)
        tree=git('write-tree',env=env)
        args=['commit-tree',tree,'-m','V20 validated offline state']
        if oid: args.extend(['-p',oid])
        commit=git(*args)
        git('push',f'--force-with-lease={REF}:{oid or ""}',remote,f'{commit}:{REF}')
        return commit

def main():
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('mode',choices=['restore','publish']); p.add_argument('path',type=Path); p.add_argument('--bootstrap',action='store_true'); p.add_argument('--expected-parent'); a=p.parse_args()
    guard()
    if os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('GITHUB_REPOSITORY','').lower()!=EXPECTED_REPO: raise ValueError('Dedicated V20 workflow required')
    if git('remote','get-url','origin').lower() not in (f'https://github.com/{EXPECTED_REPO}',f'https://github.com/{EXPECTED_REPO}.git'): raise ValueError('Unexpected origin')
    if a.mode=='restore':
        oid=remote_head('origin')
        if not oid: raise ValueError('Missing durable branch')
        fetch_state('origin',oid,a.path)
        print(oid)
    else:
        if not a.bootstrap and (not a.expected_parent or len(a.expected_parent)!=40 or any(c not in '0123456789abcdef' for c in a.expected_parent)):
            raise ValueError('Calculation parent commit required')
        publish('origin',a.path,a.bootstrap,a.expected_parent)
if __name__=='__main__': main()
