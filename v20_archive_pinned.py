"""Read-only alternative to the full archive: seven reviewed Git blob IDs."""
import base64
import hashlib
import io
import json
import urllib.request
import zipfile

BLOBS = {
    'finland/2023_fi1.txt': '38685b8dbf2ef118edeab4349d1d8394e510be62',
    'finland/2024_fi1.txt': 'a5303f94a2a41c220bc88a9e1a0bac0e0539c7b9',
    'finland/2025_fi1.txt': 'b07405f464f159b20f785190862f6fb70fcee506',
    'romania/2023-24_ro1.txt': '3a01148a9fbb013b75c93f4be8110c5177cfde0a',
    'romania/2024-25_ro1.txt': '73063e5f4853a6967ad65d43905af0c4e5b03b59',
    'russia/2023-24_ru1.txt': '3ea6829a971d1cbdf56552be0519cc125707bd99',
    'russia/2024-25_ru1.txt': '6d8b62e4345df9ccd00e98c3bf6a91757b7dc8bc',
}
LIMIT=3_000_000

def fetch_blob(sha):
    req=urllib.request.Request('https://api.github.com/repos/openfootball/europe/git/blobs/'+sha,headers={'User-Agent':'V20-research','Accept':'application/vnd.github+json'})
    with urllib.request.urlopen(req,timeout=20) as response:
        payload=response.read(LIMIT+1)
    if len(payload)>LIMIT: raise ValueError('blob response too large')
    obj=json.loads(payload)
    if obj.get('sha')!=sha or obj.get('encoding')!='base64': raise ValueError('unexpected blob identity or encoding')
    raw=base64.b64decode(''.join(obj['content'].split()),validate=True)
    if len(raw)>2_000_000 or obj.get('size')!=len(raw): raise ValueError('blob size mismatch')
    if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=sha: raise ValueError('blob hash mismatch')
    return raw

def pinned_archive(mapping, fetch=fetch_blob):
    if set(mapping)!=set(BLOBS): raise ValueError('pinned fallback requires the seven reviewed paths')
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for path,sha in sorted(BLOBS.items()):
            raw=fetch(sha)
            if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=sha: raise ValueError('blob hash mismatch')
            z.writestr('openfootball-pinned/'+path,raw)
    return out.getvalue()
