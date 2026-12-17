$ErrorActionPreference = 'Stop'
$exe = Join-Path $PSScriptRoot 'DroidBridge.exe'
if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'Place this script beside DroidBridge.exe first.' }
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut((Join-Path $desktop 'DroidBridge.lnk'))
$link.TargetPath = $exe
$link.WorkingDirectory = $PSScriptRoot
$link.IconLocation = "$exe,0"
$link.Description = 'DroidBridge Android Package Manager'
$link.Save()
