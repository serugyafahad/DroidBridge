import subprocess, shutil, zipfile, tempfile, pathlib, os
import adb_runtime

def adb(*args):
    exe, source = adb_runtime.locate()
    if not exe: raise RuntimeError('ADB not found. Open the ADB Setup tab to import official Platform Tools.')
    p = subprocess.run([exe, *args], capture_output=True, text=True, errors='replace', timeout=900, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if p.returncode: raise RuntimeError((p.stdout+'\n'+p.stderr).strip())
    return (p.stdout+'\n'+p.stderr).strip()

def devices():
    return [line.split()[:2] for line in adb('devices').splitlines()[1:] if len(line.split())>=2 and not line.startswith('*')]

def extract(path, folder):
    path=pathlib.Path(path)
    if path.suffix.lower()=='.apk': return [path]
    if path.suffix.lower() not in ('.xapk','.apks'): raise ValueError('Unsupported format')
    with zipfile.ZipFile(path) as z:
        entries=[i for i in z.infolist() if not i.is_dir() and i.filename.lower().endswith('.apk')]
        if not entries: raise ValueError('No APK entries found')
        if sum(i.file_size for i in entries)>4*1024**3: raise ValueError('Archive exceeds 4 GiB safety limit')
        if any(i.filename.lower().endswith('.obb') for i in z.infolist()): raise ValueError('OBB archives are not supported in this version')
        result=[]
        for n,i in enumerate(entries):
            dest=pathlib.Path(folder)/str(n)/pathlib.PurePosixPath(i.filename).name
            dest.parent.mkdir(parents=True)
            with z.open(i) as src, dest.open('wb') as out: shutil.copyfileobj(src,out)
            with zipfile.ZipFile(dest) as apk:
                if 'AndroidManifest.xml' not in apk.namelist(): raise ValueError(f'Invalid APK: {dest.name}')
                bad=apk.testzip()
                if bad: raise ValueError(f'Corrupted APK entry: {bad}')
            result.append(dest)
        return result

def install(serial, paths):
    if not paths: raise ValueError('Select at least one APK')
    for path in paths:
        with zipfile.ZipFile(path) as z:
            if 'AndroidManifest.xml' not in z.namelist(): raise ValueError(f'Invalid APK: {path.name}')
    if adb('-s',serial,'get-state').strip()!='device': raise RuntimeError('Selected device is not connected. Reconnect and refresh devices.')
    result=adb('-s',serial,'install' if len(paths)==1 else 'install-multiple','-r',*[str(p) for p in paths])
    if not any(line.strip()=='Success' for line in result.splitlines()): raise RuntimeError('Installation was not confirmed by Android:\n'+result)
    return result
