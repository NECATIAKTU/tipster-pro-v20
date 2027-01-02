"""Checked V274 source update; execute only after V268 workflow source stage."""
import base64,gzip,hashlib,json,os,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SHA='a08fd5d8c97d1ff8dbb1dafc49ecdeed80c4d2eca0cf49ffe714dad494af0150'
NAMES=['test_v20_ablation271.py', 'test_v20_basari215.py', 'test_v20_context272.py', 'test_v20_coverage269.py', 'test_v20_date270.py', 'test_v20_flow261_main.py', 'test_v20_history_repair274.py', 'test_v20_lineage273.py', 'test_v20_rank231.py', 'test_v20_scan226.py', 'test_v20_source229.py', 'test_v20_source232.py', 'v20_ablation271.py', 'v20_acquire269.py', 'v20_ana206.py', 'v20_context272.py', 'v20_coverage269.py', 'v20_date270.py', 'v20_history_repair274.py', 'v20_lineage273.py', 'v20_repair274_replay.py']
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,message):
    if not ok:raise SystemExit(message)
def apply(root=ROOT):
    root=Path(root).resolve();payload=root/'v20_repair274_payload.json.gz'
    need(not payload.is_symlink() and payload.is_file(),'V274 payload missing')
    data=payload.read_bytes();need(sha(data)==SHA,'V274 payload checksum')
    rows=json.loads(gzip.decompress(data))
    need(sorted(rows)==NAMES,'V274 file list')
    before={};after={};writes={}
    for n in NAMES:
        p=root/n;r=rows[n];need(not p.is_symlink() and p.parent==root,'V274 unexpected path')
        content=base64.b64decode(r['content'],validate=True);need(sha(content)==r['after'],'V274 content checksum '+n)
        if n.endswith('.py'):compile(content,n,'exec')
        current=sha(p.read_bytes()) if p.is_file() else None
        need(not p.exists() or p.is_file(),'V274 target is not file')
        before[n]=current==r['before'];after[n]=current==r['after'];writes[p]=content
        need(before[n] or after[n],'V274 unexpected source '+n)
    need(all(before.values()) or all(after.values()),'V274 mixed source state')
    if all(after.values()):print('V274 already installed');return
    # Write checked content via per-file atomic replacement. A failed batch
    # requires a clean checkout; partial mixtures are never accepted.
    for p,b in writes.items():
        fd,tmp=tempfile.mkstemp(dir=root,prefix='.v274-')
        try:
            with os.fdopen(fd,'wb') as f:
                f.write(b);f.flush();os.fsync(f.fileno())
            os.chmod(tmp,0o644)
            os.replace(tmp,p)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
    need(all(p.read_bytes()==b for p,b in writes.items()),'V274 post-write mismatch')
    print('V274 installed',len(writes),'files')
if __name__=='__main__':apply()
