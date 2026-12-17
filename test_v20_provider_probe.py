import unittest
from v20_provider_probe import probe, ENDPOINTS, LIMIT
class ProviderProbeTests(unittest.TestCase):
    def test_success_and_policy(self):
        seen=[]
        def get(url):
            seen.append(url)
            return b'[{"id":1}]' if 'openligadb' in url else b'{"matches":[{}],"events":[{}]}'
        r=probe(get); self.assertEqual(len(seen),3); self.assertEqual(r['providers']['Football-Data']['status'],'DISABLED_POLICY'); self.assertFalse(r['production']); self.assertFalse(r['live_verified']); self.assertTrue(all(r['providers'][n]['status']=='ENDPOINT_REACHABLE' for n in ENDPOINTS))
    def test_failure(self):
        def get(url): raise OSError('DNS')
        self.assertTrue(all(probe(get)['providers'][n]['status']=='FAILED' for n in ENDPOINTS))
    def test_schema(self):
        self.assertTrue(all(probe(lambda _:b'{}')['providers'][n]['status']=='FAILED' for n in ENDPOINTS))
    def test_empty(self):
        r=probe(lambda u:b'[]' if 'openligadb' in u else b'{"matches":[],"events":[]}'); self.assertTrue(all(r['providers'][n]['status']=='EMPTY_RESPONSE' for n in ENDPOINTS))
    def test_size(self):
        self.assertTrue(all(probe(lambda _:b'x'*(LIMIT+1))['providers'][n]['status']=='FAILED' for n in ENDPOINTS))

    def test_failure_classification_and_independent_providers(self):
        import socket
        from urllib.error import URLError, HTTPError
        def get(url):
            if 'githubusercontent' in url: raise URLError(socket.gaierror(-3,'DNS'))
            if 'openligadb' in url: raise HTTPError(url,429,'rate limited',{},None)
            return b'{"events":[{}]}'
        r=probe(get)['providers']
        self.assertEqual(r['OpenFootball']['error_kind'],'DNS_ERROR')
        self.assertEqual(r['OpenLigaDB']['error_kind'],'HTTP_429')
        self.assertEqual(r['ESPN']['status'],'ENDPOINT_REACHABLE')
        self.assertIn(r['OpenPlay']['status'],('PACKAGE_MISSING','RESEARCH_DOWNLOAD_NOT_TESTED'))
    def test_timeout_and_invalid_response(self):
        def get(url): raise TimeoutError('timeout')
        self.assertEqual(probe(get)['providers']['ESPN']['error_kind'],'TIMEOUT')
        self.assertEqual(probe(lambda _:b'{}')['providers']['ESPN']['error_kind'],'INVALID_RESPONSE')
