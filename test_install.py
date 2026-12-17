import unittest, tempfile, pathlib, zipfile
from unittest.mock import patch
import core
class InstallTests(unittest.TestCase):
    def test_install_once(self):
        with tempfile.TemporaryDirectory() as t:
            p=pathlib.Path(t)/'test.apk'
            with zipfile.ZipFile(p,'w') as z: z.writestr('AndroidManifest.xml','fixture')
            with patch.object(core,'adb',side_effect=['device','Performing Streamed Install\nSuccess']) as adb:
                self.assertIn('Success',core.install('serial',[p]))
                self.assertEqual(adb.call_count,2)
                self.assertEqual(adb.call_args.args,('-s','serial','install','-r',str(p)))
    def test_unconfirmed(self):
        with tempfile.TemporaryDirectory() as t:
            p=pathlib.Path(t)/'test.apk'
            with zipfile.ZipFile(p,'w') as z: z.writestr('AndroidManifest.xml','fixture')
            with patch.object(core,'adb',side_effect=['device','Failure [unknown]']):
                with self.assertRaises(RuntimeError): core.install('serial',[p])
