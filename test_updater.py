import unittest
from updater import version_tuple, checksum, release_info, REPO
class UpdaterTests(unittest.TestCase):
    def test_versions(self):
        self.assertGreater(version_tuple('v0.10.0'),version_tuple('0.9.1'))
        with self.assertRaises(ValueError): version_tuple('v0.4.0-beta')
    def test_hash(self):
        self.assertEqual(checksum('A'*64+'  DroidBridge.exe\n'),'a'*64)
        with self.assertRaises(ValueError): checksum('wrong')
    def test_release(self):
        tag='v0.5.0'
        prefix=f'https://github.com/{REPO}/releases/download/{tag}/'
        data={'tag_name':tag,'assets':[{'name':n,'browser_download_url':prefix+n,'size':100} for n in ('DroidBridge.exe','DroidBridge.exe.sha256')]}
        self.assertEqual(release_info(data,'0.4.0')['tag'],tag)
        self.assertIsNone(release_info(data,'0.5.0'))
        data['assets'][0]['browser_download_url']='https://example.com/DroidBridge.exe'
        with self.assertRaises(ValueError): release_info(data,'0.4.0')
