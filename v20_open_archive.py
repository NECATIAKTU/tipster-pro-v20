"""Manual, read-only source discovery. No production writes."""
import io, json, zipfile, re, hashlib, urllib.request
from pathlib import Path
from v20_football_txt import parse
URL='https://api.github.com/repos/openfootball/europe/zipball'
COUNTRIES={'romania':'rou','russia':'rus','finland':'fin'}
LIMIT=40_000_000

def inspect(data):
    out=[]
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if sum(i.file_size for i in z.infolist())>150_000_000: raise ValueError('archive too large')
        names=z.namelist()
        if len(names)!=len(set(names)): raise ValueError('duplicate archive paths')
        roots=set()
        for i in z.infolist():
            parts=i.filename.rstrip('/').split('/')
            if any(x in ('', '.', '..') for x in parts) or '\\' in i.filename or ':' in parts[0]:
                raise ValueError('unsafe archive path')
            roots.add(parts[0])
        if len(roots)>1: raise ValueError('multiple archive roots')
        for i in z.infolist():
            p=Path(i.filename); parts=[s.lower() for s in p.parts[1:]]
            country=parts[0] if parts and parts[0] in COUNTRIES else None
            if not country or p.suffix.lower() not in ('.txt','.json') or i.file_size>2_000_000: continue
            raw=z.read(i); years=re.findall(r'(?<!\d)(20\d{2})(?!\d)',str(p))
            out.append(dict(path=i.filename,country=country,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),years=years,production=False))
    return out

def main():
    req=urllib.request.Request(URL,headers={'User-Agent':'V20-research','Accept':'application/vnd.github+json'})
    with urllib.request.urlopen(req,timeout=60) as r: data=r.read(LIMIT+1)
    if len(data)>LIMIT: raise ValueError('download too large')
    rows=inspect(data)
    if not rows: raise ValueError('no target files discovered')
    Path('v20_archive_discovery').mkdir(exist_ok=True)
    Path('v20_archive_discovery/report.json').write_text(json.dumps({'source':URL,'archive_sha256':hashlib.sha256(data).hexdigest(),'files':rows,'production':False},indent=2),encoding='utf-8')
if __name__=='__main__': main()
