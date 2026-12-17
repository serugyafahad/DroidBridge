# Installs the official binaries beside DroidBridge.exe for personal portable use.
$ErrorActionPreference = 'Stop'
$target = Join-Path $PSScriptRoot 'platform-tools'
if (Test-Path $target) { throw "platform-tools already exists. Close DroidBridge and rename it before replacing." }
Write-Host 'Read the official Android SDK license at https://developer.android.com/tools/releases/platform-tools'
Start-Process 'https://developer.android.com/tools/releases/platform-tools'
$answer = Read-Host 'After reviewing the terms, type ACCEPT to download the official Windows Platform Tools for your own use'
if ($answer -cne 'ACCEPT') { Write-Host 'Cancelled'; exit 0 }
$tmp = Join-Path ([System.IO.Path]::GetTempPath()) ('DroidBridge-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $tmp | Out-Null
try {
    $zip = Join-Path $tmp 'platform-tools.zip'
    Invoke-WebRequest 'https://dl.google.com/android/repository/platform-tools-latest-windows.zip' -OutFile $zip
    Expand-Archive -LiteralPath $zip -DestinationPath $tmp
    $source = Join-Path $tmp 'platform-tools'
    foreach ($name in @('adb.exe','AdbWinApi.dll','AdbWinUsbApi.dll','NOTICE.txt')) {
        if (-not (Test-Path (Join-Path $source $name) -PathType Leaf)) { throw "Missing $name" }
    }
    & (Join-Path $source 'adb.exe') version
    if ($LASTEXITCODE -ne 0) { throw 'ADB version check failed' }
    Move-Item -LiteralPath $source -Destination $target
    Write-Host "ADB installed beside DroidBridge: $target"
} finally { Remove-Item -LiteralPath $tmp -Recurse -Force }
