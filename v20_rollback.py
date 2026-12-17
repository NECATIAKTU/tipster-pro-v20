"""Persistent rollback for declared offline outputs, under workspace lock."""
import os, tempfile, json
from pathlib import Path
from v20_kabul import write
JOURNAL='.v20-rollback'
def sync(p):
    fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)
def atomic_bytes(p,data):
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
        tmp=Path(f.name)
        try:
            f.write(data); f.flush(); os.fsync(f.fileno()); os.replace(tmp,p)
        finally: tmp.unlink(missing_ok=True)
    sync(p.parent)
def discard(out):
    with tempfile.TemporaryDirectory(dir=out,prefix='.v20-discard-') as tmp:
        os.replace(out/JOURNAL,Path(tmp)/'old'); sync(out)
def safe(name):
    return Path(name).name==name and name.endswith('.json') and name not in ('joint_receipt.json','manifest.json')
def begin(out,names):
    if (out/JOURNAL).exists(): raise RuntimeError('Pending rollback')
    with tempfile.TemporaryDirectory(dir=out,prefix='.v20-prepare-') as tmp:
        stage=Path(tmp)/'journal'; stage.mkdir(); manifest={}
        for name in sorted(set(names)):
            if not safe(name): raise ValueError('Unsafe output')
            p=out/name
            if p.is_symlink() or (p.exists() and not p.is_file()): raise RuntimeError('Unsafe output')
            manifest[name]=p.exists()
            if p.exists(): atomic_bytes(stage/name,p.read_bytes())
        write(stage/'manifest.json',manifest); os.replace(stage,out/JOURNAL); sync(out)
def recover(out, failure=None):
    journal=out/JOURNAL
    if not journal.exists() and not journal.is_symlink(): return False
    if journal.is_symlink() or not journal.is_dir(): raise RuntimeError('Unsafe journal')
    manifest=json.loads((journal/'manifest.json').read_text())
    for name,existed in manifest.items():
        if not safe(name) or type(existed) is not bool: raise RuntimeError('Invalid journal')
        if existed and ((journal/name).is_symlink() or not (journal/name).is_file()): raise RuntimeError('Missing backup')
    write(out/'joint_receipt.json',{'status':'FAILED','production':False,'reason':'Rollback after interruption or failure', **(failure or {})})
    for name,existed in manifest.items():
        if existed: atomic_bytes(out/name,(journal/name).read_bytes())
        else: (out/name).unlink(missing_ok=True)
    sync(out); discard(out); return True
