"""Locate portable or user-installed Android Platform Tools without changing PATH."""
import os, pathlib, shutil, sys, subprocess, tempfile, zipfile

EXE = 'adb.exe' if os.name == 'nt' else 'adb'
REQUIRED = ('adb.exe','AdbWinApi.dll','AdbWinUsbApi.dll')
def managed_dir():
    return pathlib.Path(os.environ.get('LOCALAPPDATA',str(pathlib.Path.home()/'.local/share')))/'DroidBridge'/'platform-tools'

def app_dir():
    return pathlib.Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent

def valid(directory):
    directory=pathlib.Path(directory)
    return (directory/EXE).is_file() and (os.name!='nt' or all((directory/n).is_file() for n in REQUIRED))

def locate():
    candidates=[('Portable',app_dir()/'platform-tools'),('App-managed',managed_dir())]
    if getattr(sys,'_MEIPASS',None): candidates.insert(1,('Embedded',pathlib.Path(sys._MEIPASS)/'platform-tools'))
    for label,folder in candidates:
        if valid(folder): return str(folder/EXE),label
    found=shutil.which('adb')
    if found: return str(pathlib.Path(found).absolute()),'System PATH'
    for var in ('ANDROID_HOME','ANDROID_SDK_ROOT'):
        if os.environ.get(var):
            folder=pathlib.Path(os.environ[var])/'platform-tools'
            if valid(folder): return str(folder/EXE),'Android SDK'
    if os.environ.get('LOCALAPPDATA'):
        folder=pathlib.Path(os.environ['LOCALAPPDATA'])/'Android'/'Sdk'/'platform-tools'
        if valid(folder): return str(folder/EXE),'Android SDK'
    return None,'Not found'

def import_tools(archive, target=None, verify=True):
    """Import an official ZIP selected by the user. Preserve all top-level files and notices."""
    target=pathlib.Path(target) if target is not None else managed_dir()
    if target.exists(): raise FileExistsError('Managed tools already exist. Remove or rename that folder while DroidBridge and ADB are closed before replacing them.')
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='adb-import-',dir=target.parent) as temp:
        stage=pathlib.Path(temp)/'platform-tools'; stage.mkdir()
        with zipfile.ZipFile(archive) as z:
            entries=[i for i in z.infolist() if not i.is_dir() and i.filename.startswith('platform-tools/')]
            if sum(i.file_size for i in entries)>500*1024**2: raise ValueError('Platform Tools archive exceeds safety limit')
            names=set()
            for i in entries:
                name=i.filename.removeprefix('platform-tools/')
                if '/' in name: continue
                if not name or name in ('.','..') or any(c in name for c in '\\:') or name.casefold() in names: raise ValueError('Invalid or duplicate archive filename')
                names.add(name.casefold())
                with z.open(i) as src,(stage/name).open('xb') as dst: shutil.copyfileobj(src,dst)
        if not all((stage/n).is_file() for n in REQUIRED): raise ValueError('Missing Windows ADB executable or DLLs')
        if not (stage/'NOTICE.txt').is_file(): raise ValueError('Official Platform Tools NOTICE.txt missing')
        if verify:
            result=subprocess.run([str(stage/'adb.exe'),'version'],capture_output=True,text=True,timeout=20,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            if result.returncode or 'Android Debug Bridge' not in result.stdout: raise RuntimeError('ADB version check failed')
        stage.rename(target)
    return str(target)
