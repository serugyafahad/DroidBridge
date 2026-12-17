# DroidBridge — Stage 01
Native Python/PySide6 Android package installer for Windows. Requires trusted packages, authorized USB debugging and ADB on PATH.

## Run in PowerShell
```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```
Select a device and package. For split archives manually check the base APK and matching architecture/DPI splits; for the Jigsaw example check all three. APKS archives may contain multiple mutually exclusive variants; do not select all blindly. Archive CRC checks are not signature or malware verification. Android performs installation validation. OBB archives are not supported yet. Existing apps are updated with -r, without uninstalling first.

## Development status
Stage 01 source implementation; Windows GUI/device testing pending. Intelligent split selection, wireless pairing, backups, history and EXE packaging are future phases.

## Tests
`python -m unittest -v`
