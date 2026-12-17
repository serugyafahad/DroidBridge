import unittest, tempfile, pathlib, zipfile, io
import core
class ArchiveTests(unittest.TestCase):
    def test_extract(self):
        with tempfile.TemporaryDirectory() as t:
            root=pathlib.Path(t); b=io.BytesIO()
            with zipfile.ZipFile(b,'w') as z: z.writestr('AndroidManifest.xml','fixture')
            p=root/'sample.xapk'
            with zipfile.ZipFile(p,'w') as z: z.writestr('../base.apk',b.getvalue()); z.writestr('config.arm64_v8a.apk',b.getvalue())
            parts=core.extract(p,root/'out'); self.assertEqual(len(parts),2); self.assertTrue(all(x.is_relative_to(root/'out') for x in parts))
    def test_invalid(self):
        with tempfile.TemporaryDirectory() as t:
            p=pathlib.Path(t)/'bad.xapk'
            with zipfile.ZipFile(p,'w') as z: z.writestr('base.apk','not an apk')
            with self.assertRaises(zipfile.BadZipFile): core.extract(p,pathlib.Path(t)/'out')
