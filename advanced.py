"""Device-aware operations; never use a local or remote shell for user input."""
import ipaddress, re, pathlib, zipfile, tempfile, json, os, datetime
from core import adb

DPI={'ldpi':120,'mdpi':160,'tvdpi':213,'hdpi':240,'xhdpi':320,'xxhdpi':480,'xxxhdpi':640}
ABIS=('arm64_v8a','armeabi_v7a','armeabi','x86_64','x86','riscv64')
PKG=re.compile(r'[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)+\Z')

def package_id(value):
    if not PKG.fullmatch(value): raise ValueError('Invalid package identifier')
    return value

def device_info(serial):
    def cmd(*a): return adb('-s',serial,'shell',*a)
    props={k:cmd('getprop',v).strip() for k,v in {
        'model':'ro.product.model','android':'ro.build.version.release',
        'sdk':'ro.build.version.sdk','abis':'ro.product.cpu.abilist',
        'locale':'persist.sys.locale'}.items()}
    d=cmd('wm','density')
    values=re.findall(r'(?:Physical|Override) density:\s*(\d+)',d)
    props['dpi']=int(values[-1]) if values else 0
    props['abis']=props['abis'].split(',') if props['abis'] else []
    return props

def recommend(paths, info):
    """Conservative filename heuristic, not a bundletool manifest resolver."""
    paths=list(paths)
    if len(paths)==1: return set(paths),['Single APK; Android validates compatibility.']
    names=[p.name.lower() for p in paths]
    # Full variants and feature modules are not safely inferred by filename.
    universal=[p for p in paths if p.name.lower()=='universal.apk']
    if universal and len(universal)==1: return set(universal),['Universal APK found; review before installing.']
    base=[p for p in paths if p.name.lower() in ('base.apk','base-master.apk') or not p.name.lower().startswith(('config.','split_config.'))]
    if len(base)!=1: return set(),['Ambiguous base or multi-variant archive: select a coherent set manually.']
    chosen=set(base); notes=[]
    abi={}; dpi={}; languages={}
    for p in paths:
        if p in chosen: continue
        name=p.stem.lower().removeprefix('split_config.').removeprefix('config.')
        if name in ABIS: abi.setdefault(name,[]).append(p)
        elif name in DPI: dpi.setdefault(name,[]).append(p)
        elif re.fullmatch(r'[a-z]{2,3}(?:[-_]r?[a-z]{2})?',name): languages.setdefault(name,[]).append(p)
        else: notes.append('Review unknown split: '+p.name)
    if abi:
        match=next((a.replace('-','_') for a in info.get('abis',[]) if a.replace('-','_') in abi),None)
        if not match or len(abi[match])!=1: return set(),['No unique compatible ABI split.']
        chosen.update(abi[match])
    if dpi:
        density=info.get('dpi',0)
        if not density: return set(),['Device density unavailable; choose manually.']
        key=min(dpi,key=lambda k:(abs(DPI[k]-density),-DPI[k]))
        if len(dpi[key])!=1: return set(),['Ambiguous density split.']
        chosen.update(dpi[key])
    locale=info.get('locale','').lower().replace('_','-').split('-')[0]
    for key,items in languages.items():
        if key==locale and len(items)==1: chosen.update(items)
    notes.insert(0,'Suggested base, ABI, density and language; review required. Unknown feature splits are not selected.')
    return chosen,notes

def endpoint(value):
    host,sep,port=value.strip().rpartition(':')
    if not sep or not port.isdecimal() or not 1<=int(port)<=65535: raise ValueError('Enter IP address and port, e.g. 192.168.1.20:37123')
    ipaddress.ip_address(host.strip('[]'))
    return value.strip()

def pair(address,code):
    if not re.fullmatch(r'\d{6}',code): raise ValueError('Enter the six-digit pairing code')
    result=adb('pair',endpoint(address),code)
    if 'successfully paired' not in result.lower(): raise RuntimeError(result)
    return result

def connect(address):
    result=adb('connect',endpoint(address))
    if not any(x in result.lower() for x in ('connected to','already connected')): raise RuntimeError(result)
    return result

def apps(serial,system=False):
    result=adb('-s',serial,'shell','pm','list','packages',*([] if system else ['-3']))
    return sorted(package_id(x[8:].strip()) for x in result.splitlines() if x.startswith('package:') and PKG.fullmatch(x[8:].strip()))

def app_info(serial,pkg):
    result=adb('-s',serial,'shell','dumpsys','package',package_id(pkg))
    return '\n'.join(x.strip() for x in result.splitlines() if any(k in x for k in ('versionName=','versionCode=','firstInstallTime=','lastUpdateTime=','targetSdk=')))

def uninstall(serial,pkg):
    result=adb('-s',serial,'uninstall',package_id(pkg))
    if 'Success' not in result: raise RuntimeError(result)
    return result

def backup(serial,pkg,destination):
    pkg=package_id(pkg); destination=pathlib.Path(destination)
    if destination.exists(): raise FileExistsError('Backup destination already exists')
    output=adb('-s',serial,'shell','pm','path',pkg)
    remote=[x[8:].strip() for x in output.splitlines() if x.startswith('package:')]
    if not remote: raise ValueError('No APK paths returned')
    with tempfile.TemporaryDirectory() as t:
        root=pathlib.Path(t); parts=[]
        for i,path in enumerate(remote):
            if not path.startswith('/') or not path.endswith('.apk'): raise ValueError('Unexpected package path')
            name=pathlib.PurePosixPath(path).name
            if name in [p.name for p in parts]: raise ValueError('Duplicate APK filename')
            local=root/name; adb('-s',serial,'pull',path,str(local))
            with zipfile.ZipFile(local) as z:
                if 'AndroidManifest.xml' not in z.namelist() or z.testzip(): raise ValueError('Invalid backup APK')
            parts.append(local)
        temp=destination.with_name(destination.name+'.partial')
        try:
            with zipfile.ZipFile(temp,'x',zipfile.ZIP_DEFLATED) as z:
                for p in parts: z.write(p,p.name)
                z.writestr('droidbridge.json',json.dumps({'package':pkg,'type':'apk-only','parts':[p.name for p in parts]}))
            if destination.exists(): raise FileExistsError(destination)
            os.rename(temp,destination)
        finally:
            if temp.exists(): temp.unlink()
    return str(destination)

def record(file,operation,device,subject,status,detail):
    file=pathlib.Path(file); file.parent.mkdir(parents=True,exist_ok=True)
    item=dict(time=datetime.datetime.now().astimezone().isoformat(timespec='seconds'),operation=operation,device=device,subject=subject,status=status,detail=str(detail)[:4000])
    with file.open('a',encoding='utf-8') as f: f.write(json.dumps(item,ensure_ascii=False)+'\n')

def history(file):
    file=pathlib.Path(file)
    if not file.exists(): return []
    rows=[]
    for line in file.read_text(encoding='utf-8').splitlines():
        try: rows.append(json.loads(line))
        except ValueError: continue
    return rows[-1000:][::-1]
