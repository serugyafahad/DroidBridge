import unittest, tempfile, pathlib, zipfile
from unittest.mock import patch
import adb_runtime as a
class RuntimeTests(unittest.TestCase):
    def test_portable_priority(self):
        with tempfile.TemporaryDirectory() as t:
            root=pathlib.Path(t); d=root/'platform-tools'; d.mkdir()
            for n in set(a.REQUIRED+(a.EXE,)): (d/n).touch()
            with patch.object(a,'app_dir',return_value=root),patch.object(a.shutil,'which',return_value='system-adb'):
                self.assertEqual(a.locate(),(str(d/a.EXE),'Portable'))
    def test_import(self):
        with tempfile.TemporaryDirectory() as t:
            root=pathlib.Path(t); archive=root/'tools.zip'; target=root/'managed'
            with zipfile.ZipFile(archive,'w') as z:
                for n in a.REQUIRED+('NOTICE.txt',): z.writestr('platform-tools/'+n,'fixture')
            a.import_tools(archive,target,verify=False)
            self.assertTrue((target/'adb.exe').exists())
            self.assertTrue((target/'NOTICE.txt').exists())
            with self.assertRaises(FileExistsError): a.import_tools(archive,target,verify=False)
    def test_incomplete(self):
        with tempfile.TemporaryDirectory() as t:
            root=pathlib.Path(t); archive=root/'tools.zip'
            with zipfile.ZipFile(archive,'w') as z: z.writestr('platform-tools/adb.exe','fixture')
            with self.assertRaises(ValueError): a.import_tools(archive,root/'managed',verify=False)
            self.assertFalse((root/'managed').exists())
