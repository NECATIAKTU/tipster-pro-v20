import unittest,io,zipfile
from v20_open_archive import inspect
class TestArchive(unittest.TestCase):
    def test_discovery(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z:
            z.writestr('root/finland/2025/foo.txt','data')
            z.writestr('root/romania/2024/foo.json','{}')
            z.writestr('root/other/2025/foo.txt','data')
        r=inspect(b.getvalue()); self.assertEqual(len(r),2); self.assertFalse(r[0]['production']); self.assertEqual(len(r[0]['sha256']),64)
    def test_empty(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w'): pass
        self.assertEqual(inspect(b.getvalue()),[])
    def test_invalid(self):
        with self.assertRaises(zipfile.BadZipFile): inspect(b'bad')

    def test_unsafe_path(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z: z.writestr('root/finland/../x.txt','data')
        with self.assertRaises(ValueError): inspect(b.getvalue())
    def test_multiple_roots(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z:
            z.writestr('root/finland/a.txt','data'); z.writestr('other/finland/a.txt','data')
        with self.assertRaises(ValueError): inspect(b.getvalue())
    def test_nested_country_not_accepted(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z: z.writestr('root/other/finland/a.txt','data')
        self.assertEqual(inspect(b.getvalue()),[])
