"""Explicit, checksum-verified Windows executable updates from our GitHub releases."""
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import urllib.request

VERSION = '0.5.3'
REPO = 'serugyafahad/DroidBridge'
API = f'https://api.github.com/repos/{REPO}/releases/latest'
LIMIT = 200 * 1024 * 1024

def version_tuple(value):
    if not isinstance(value, str) or not re.fullmatch(r'v?\d+\.\d+\.\d+', value):
        raise ValueError('Unsupported release version')
    return tuple(int(x) for x in value.lstrip('v').split('.'))

def request(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':'DroidBridge/'+VERSION,'Accept':'application/vnd.github+json'}), timeout=30)

def release_info(data, current=VERSION):
    tag = data.get('tag_name','')
    if data.get('draft') or data.get('prerelease') or version_tuple(tag) <= version_tuple(current):
        return None
    assets = {a['name']:a for a in data.get('assets',[])}
    prefix = f'https://github.com/{REPO}/releases/download/{tag}/'
    for name in ('DroidBridge.exe','DroidBridge.exe.sha256'):
        a = assets.get(name)
        if not a or a.get('browser_download_url') != prefix+name:
            raise ValueError('Release is missing expected update assets')
    size = assets['DroidBridge.exe'].get('size',0)
    if not isinstance(size,int) or not 1 <= size <= LIMIT:
        raise ValueError('Invalid executable download size')
    return {'tag':tag,'size':size,'exe':prefix+'DroidBridge.exe','hash':prefix+'DroidBridge.exe.sha256'}

def check():
    with request(API) as r:
        return release_info(json.loads(r.read(2*1024*1024)))

def checksum(text):
    m = re.fullmatch(r'\s*([a-fA-F0-9]{64})(?:[ \t]+\*?DroidBridge\.exe)?\s*', text)
    if not m: raise ValueError('Invalid SHA-256 manifest')
    return m.group(1).lower()

def download(info, folder):
    with request(info['hash']) as r:
        expected = checksum(r.read(1024).decode('utf-8-sig'))
    folder = pathlib.Path(folder)
    fd, name = tempfile.mkstemp(prefix='.DroidBridge-update-',suffix='.exe',dir=folder)
    target = pathlib.Path(name)
    digest = hashlib.sha256()
    count = 0
    try:
        with os.fdopen(fd,'wb') as f, request(info['exe']) as r:
            while chunk := r.read(1024*1024):
                count += len(chunk)
                if count > info['size'] or count > LIMIT: raise ValueError('Unexpected update size')
                digest.update(chunk); f.write(chunk)
        if count != info['size'] or digest.hexdigest() != expected:
            raise ValueError('Update checksum or size mismatch')
        return target, expected
    except BaseException:
        target.unlink(missing_ok=True)
        raise

# Run a fixed PowerShell helper from the same directory as the target executable.
# All user-controlled paths are passed through environment variables, not interpolated into code.
HELPER = r'''
$ErrorActionPreference = 'Stop'
$env:PYINSTALLER_RESET_ENVIRONMENT = '1'
$target = $env:DB_TARGET
$staged = $env:DB_STAGED
$backup = $target + '.previous'
$log = $target + '.update.log'
try {
    $p = Get-Process -Id ([int]$env:DB_PID) -ErrorAction SilentlyContinue
    if ($p -and -not $p.WaitForExit(120000)) { throw 'DroidBridge did not close' }
    # The onefile bootloader parent can still hold the executable briefly after its child exits.
    if ($env:DB_PARENT_PID) {
        $parent = Get-Process -Id ([int]$env:DB_PARENT_PID) -ErrorAction SilentlyContinue
        if ($parent -and -not $parent.WaitForExit(120000)) { throw 'DroidBridge bootloader did not close' }
    }
    if ((Get-FileHash -LiteralPath $staged -Algorithm SHA256).Hash.ToLower() -ne $env:DB_HASH) { throw 'Checksum mismatch' }
    $test = Start-Process -FilePath $staged -ArgumentList '--smoke-test' -PassThru
    if (-not $test.WaitForExit(120000)) { $test.Kill(); throw 'New version startup test timed out' }
    if ($test.ExitCode -ne 0) { throw 'New version startup test failed' }
    if (Test-Path -LiteralPath $backup) { Remove-Item -LiteralPath $backup -Force }
    [System.IO.File]::Replace($staged,$target,$backup)
    'Update installed; previous executable retained. Open DroidBridge manually from Explorer.' | Set-Content -LiteralPath $log
    Add-Type -AssemblyName System.Windows.Forms
    [void][System.Windows.Forms.MessageBox]::Show('Update installed. Open DroidBridge again from File Explorer.','DroidBridge update')
} catch {
    $_.ToString() | Set-Content -LiteralPath $log
    Add-Type -AssemblyName System.Windows.Forms
    [void][System.Windows.Forms.MessageBox]::Show('Update failed. Open the existing EXE manually. See '+$log,'DroidBridge update')
    exit 1
}
'''
def restart_environment(environ):
    env = {k:v for k,v in environ.items() if not k.upper().startswith(('_PYI_', '_MEI')) and k.upper() not in ('QT_PLUGIN_PATH','QT_QPA_PLATFORM_PLUGIN_PATH','PYTHONHOME','PYTHONPATH')}
    env['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
    return env

def folder_build():
    return bool(getattr(sys,'frozen',False) and getattr(sys,'_MEIPASS',None) and pathlib.Path(sys._MEIPASS).resolve() == pathlib.Path(sys.executable).resolve().parent/'_internal')

def schedule(staged, expected):
    if os.name != 'nt' or not getattr(sys,'frozen',False):
        raise RuntimeError('In-place updates require the compiled Windows executable')
    if folder_build(): raise RuntimeError('Folder edition requires a complete folder update')
    target = pathlib.Path(sys.executable).resolve()
    staged = pathlib.Path(staged).resolve()
    if staged.parent != target.parent or staged == target:
        raise ValueError('Update must be staged beside the executable')
    ps = pathlib.Path(os.environ.get('SystemRoot',r'C:\Windows'))/'System32'/'WindowsPowerShell'/'v1.0'/'powershell.exe'
    env = restart_environment(os.environ)
    env.update(DB_TARGET=str(target),DB_STAGED=str(staged),DB_PID=str(os.getpid()),DB_PARENT_PID=str(os.getppid()),DB_HASH=expected)
    import base64
    encoded = base64.b64encode(HELPER.encode('utf-16le')).decode('ascii')
    import ctypes
    # External PowerShell must not inherit the frozen application's DLL search directory.
    kernel = ctypes.windll.kernel32
    kernel.SetDllDirectoryW(None)
    try:
        subprocess.Popen([str(ps),'-NoProfile','-NonInteractive','-EncodedCommand',encoded],env=env,cwd=str(target.parent),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    finally:
        if getattr(sys,'_MEIPASS',None): kernel.SetDllDirectoryW(str(sys._MEIPASS))
