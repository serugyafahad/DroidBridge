import unittest
from pathlib import Path
from advanced import recommend,endpoint,package_id
class SelectionTests(unittest.TestCase):
    def test_jigsaw(self):
        parts=list(map(Path,['com.veraxen.jigsaw.apk','config.arm64_v8a.apk','config.armeabi_v7a.apk','config.xxhdpi.apk']))
        selected,_=recommend(parts,{'abis':['arm64-v8a','armeabi-v7a'],'dpi':238})
        self.assertEqual(selected,{parts[0],parts[1],parts[3]})
    def test_unknown_abi(self):
        parts=list(map(Path,['base.apk','config.x86.apk']))
        self.assertFalse(recommend(parts,{'abis':['arm64-v8a'],'dpi':240})[0])
    def test_ambiguous_variants(self):
        self.assertFalse(recommend([Path('a.apk'),Path('b.apk')],{})[0])
    def test_nearest_dpi(self):
        parts=list(map(Path,['base.apk','config.hdpi.apk','config.xxhdpi.apk']))
        self.assertEqual(recommend(parts,{'dpi':238})[0],{parts[0],parts[1]})
    def test_endpoint(self):
        self.assertEqual(endpoint('192.168.1.2:1234'),'192.168.1.2:1234')
        for bad in ['foo:1234','192.168.1.2:0','192.168.1.2:99999']:
            with self.assertRaises(ValueError): endpoint(bad)
    def test_package(self):
        with self.assertRaises(ValueError): package_id('com.foo; rm')
