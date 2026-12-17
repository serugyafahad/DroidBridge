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

VERSION = '0.5.8'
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
$target = $env:DB_TARGET
$staged = $env:DB_STAGED
$backup = $target + '.previous'
$log = $target + '.update.log'
$marker = $staged + '.ready'
$replaced = $false
$launched = $null
$ci = $env:DB_TEST -eq '1'
function Get-Sha256([string]$path) {
    $stream = [System.IO.File]::OpenRead($path)
    try {
        $sha = [System.Security.Cryptography.SHA256]::Create()
        try { return [System.BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','').ToLowerInvariant() }
        finally { $sha.Dispose() }
    } finally { $stream.Dispose() }
}
function Clean-Environment {
    Get-ChildItem Env: | Where-Object { $_.Name -match '^(_PYI_|_MEI)' -or $_.Name -in @('QT_PLUGIN_PATH','QT_QPA_PLATFORM_PLUGIN_PATH','PYTHONHOME','PYTHONPATH') } | ForEach-Object { Remove-Item -LiteralPath ('Env:'+$_.Name) }
    $env:PYINSTALLER_RESET_ENVIRONMENT = '1'
}
function Start-Fresh($exe,$arguments) {
    Clean-Environment
    $psi = [System.Diagnostics.ProcessStartInfo]::new()
    $psi.FileName = $exe
    $psi.WorkingDirectory = [System.IO.Path]::GetDirectoryName($exe)
    $psi.UseShellExecute = $false
    $psi.Arguments = $arguments
    return [System.Diagnostics.Process]::Start($psi)
}
function Stop-Tree($proc) {
    if ($null -ne $proc -and -not $proc.HasExited) {
        & "$env:SystemRoot\System32\taskkill.exe" /PID $proc.Id /T /F | Out-Null
        if (-not $proc.WaitForExit(15000)) { throw 'Updated process could not be stopped' }
    }
}
try {
    foreach ($idText in @($env:DB_PID,$env:DB_PARENT_PID)) {
        if ($idText) {
            $old = Get-Process -Id ([int]$idText) -ErrorAction SilentlyContinue
            if ($old -and -not $old.WaitForExit(120000)) { throw 'Old application did not close' }
        }
    }
    if ((Get-Sha256 $staged) -ne $env:DB_HASH) { throw 'Checksum mismatch' }
    $test = Start-Fresh $staged '--smoke-test'
    if (-not $test.WaitForExit(120000)) { Stop-Tree $test; throw 'Startup test timed out' }
    if ($test.ExitCode -ne 0) { throw 'Startup test failed' }
    if (Test-Path -LiteralPath $backup) { Remove-Item -LiteralPath $backup -Force }
    [System.IO.File]::Replace($staged,$target,$backup)
    $replaced = $true
    $env:DB_READY_FILE = $marker
    $env:DB_READY_TOKEN = [guid]::NewGuid().ToString('N')
    $token = $env:DB_READY_TOKEN
    $arg = if ($ci) { '--update-integration-child' } else { '--updated-launch' }
    $launched = Start-Fresh $target $arg
    $deadline = [DateTime]::UtcNow.AddSeconds(90)
    $ready = $false
    while ([DateTime]::UtcNow -lt $deadline) {
        if ((Test-Path -LiteralPath $marker) -and ((Get-Content -LiteralPath $marker -Raw).Trim() -eq $token)) { $ready = $true; break }
        if ($launched.HasExited) { throw 'Updated application exited before readiness confirmation' }
        Start-Sleep -Milliseconds 200
    }
    if (-not $ready) { throw 'Updated application did not confirm GUI readiness' }
    Remove-Item -LiteralPath $marker -ErrorAction SilentlyContinue
    'SUCCESS: executable replaced and GUI readiness confirmed.' | Set-Content -LiteralPath $log
    if ($ci) { if (-not $launched.WaitForExit(15000)) { Stop-Tree $launched; throw 'Integration child failed to exit' } }
    exit 0
} catch {
    $reason = $_.ToString()
    try {
        Stop-Tree $launched
        if ($replaced) { [System.IO.File]::Replace($backup,$target,$null) }
        Remove-Item Env:DB_READY_FILE,Env:DB_READY_TOKEN -ErrorAction SilentlyContinue
        if (-not $ci) { $null = Start-Fresh $target '' }
        ('FAILED: '+$reason+'; previous executable retained or restored.') | Set-Content -LiteralPath $log
    } catch {
        ('RECOVERY REQUIRED: '+$reason+'; '+$_.ToString()) | Set-Content -LiteralPath $log
    }
    exit 1
}
'''
def restart_environment(environ):
    env = {k:v for k,v in environ.items() if not k.upper().startswith(('_PYI_', '_MEI')) and k.upper() not in ('QT_PLUGIN_PATH','QT_QPA_PLATFORM_PLUGIN_PATH','PYTHONHOME','PYTHONPATH')}
    # Do not inherit PowerShell 7 module paths when launching Windows PowerShell 5.1.
    for key in list(env):
        if key.upper() == 'PSMODULEPATH': env.pop(key)
    env.pop('DB_READY_FILE',None)
    env.pop('DB_READY_TOKEN',None)
    env['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
    return env

def folder_build():
    return bool(getattr(sys,'frozen',False) and getattr(sys,'_MEIPASS',None) and pathlib.Path(sys._MEIPASS).resolve() == pathlib.Path(sys.executable).resolve().parent/'_internal')

def schedule(staged, expected, integration=False):
    if os.name != 'nt' or not getattr(sys,'frozen',False):
        raise RuntimeError('In-place updates require the compiled Windows executable')
    if folder_build(): raise RuntimeError('Folder edition requires a complete folder update')
    target = pathlib.Path(sys.executable).resolve()
    staged = pathlib.Path(staged).resolve()
    if staged.parent != target.parent or staged == target:
        raise ValueError('Update must be staged beside the executable')
    ps = pathlib.Path(os.environ.get('SystemRoot',r'C:\Windows'))/'System32'/'WindowsPowerShell'/'v1.0'/'powershell.exe'
    env = restart_environment(os.environ)
    env.update(DB_TARGET=str(target),DB_STAGED=str(staged),DB_PID=str(os.getpid()),DB_PARENT_PID=str(os.getppid()),DB_HASH=expected,DB_TEST='1' if integration else '0')
    import base64
    encoded = base64.b64encode(HELPER.encode('utf-16le')).decode('ascii')
    import ctypes
    # External PowerShell must not inherit the frozen application's DLL search directory.
    kernel = ctypes.windll.kernel32
    kernel.SetDllDirectoryW(None)
    try:
        return subprocess.Popen([str(ps),'-NoProfile','-NonInteractive','-EncodedCommand',encoded],env=env,cwd=str(target.parent),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    finally:
        if getattr(sys,'_MEIPASS',None): kernel.SetDllDirectoryW(str(sys._MEIPASS))

def acknowledge_startup():
    """Called only after the new GUI has entered its event loop."""
    marker=os.environ.pop('DB_READY_FILE',None)
    token=os.environ.pop('DB_READY_TOKEN',None)
    if marker and token:
        path=pathlib.Path(marker)
        if path.parent.resolve()!=pathlib.Path(sys.executable).resolve().parent or not path.name.startswith('.DroidBridge-update-') or not path.name.endswith('.exe.ready'):
            raise ValueError('Invalid update readiness path')
        path.write_text(token,encoding='utf-8')
