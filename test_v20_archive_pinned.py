import hashlib, unittest, zipfile, io, base64, json, urllib.error
from unittest.mock import patch, MagicMock
from v20_archive_pinned import fetch_blob, pinned_archive, BLOBS
from v20_archive_manual import download_archive, load_mapping

def sha(raw): return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
class PinnedTests(unittest.TestCase):
    def test_blob(self):
        raw=b'example'; ident=sha(raw); response=MagicMock(); response.__enter__.return_value.read.return_value=json.dumps(dict(sha=ident,encoding='base64',size=len(raw),content=base64.b64encode(raw).decode())).encode()
        with patch('urllib.request.urlopen',return_value=response): self.assertEqual(fetch_blob(ident),raw)
    def test_wrong_hash(self):
        with patch('v20_archive_pinned.BLOBS',{'finland/a.txt':'0'*40}):
            with self.assertRaises(ValueError): pinned_archive({'finland/a.txt':{}},lambda _:b'a')
    def test_archive(self):
        with patch('v20_archive_pinned.BLOBS',{'finland/a.txt':sha(b'a')}):
            data=pinned_archive({'finland/a.txt':{}},lambda _:b'a')
            with zipfile.ZipFile(io.BytesIO(data)) as z: self.assertEqual(z.read('openfootball-pinned/finland/a.txt'),b'a')
    def test_wrong_mapping(self):
        with self.assertRaises(ValueError): pinned_archive({})
    def test_fallback(self):
        with patch('urllib.request.urlopen',side_effect=urllib.error.URLError('offline')),patch('v20_archive_pinned.pinned_archive',return_value=b'archive') as p:
            self.assertEqual(download_archive('verified'),(b'archive','pinned_blobs'));p.assert_called_once_with(load_mapping('verified'))
            with self.assertRaises(urllib.error.URLError): download_archive('{}')
    def test_direct(self):
        with patch('v20_archive_pinned.pinned_archive',return_value=b'archive'):
            self.assertEqual(download_archive('pinned'),(b'archive','pinned_blobs'))
