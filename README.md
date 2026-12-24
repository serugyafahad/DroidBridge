# DroidBridge 0.5.8

![DroidBridge application icon](assets/DroidBridge.webp)
Native Windows Android package manager using PySide6 and ADB.

## Download for Windows

[**Download latest DroidBridge.exe**](https://github.com/serugyafahad/DroidBridge/releases/latest/download/DroidBridge.exe) · [Persistent-runtime folder (recommended for DLL errors)](https://github.com/serugyafahad/DroidBridge/releases/latest/download/DroidBridge-Folder.zip) · [Portable ZIP](https://github.com/serugyafahad/DroidBridge/releases/latest/download/DroidBridge-Windows.zip) · [All releases](https://github.com/serugyafahad/DroidBridge/releases)

The direct EXE link follows the latest published stable release. Starting with v0.4.0, releases include the standalone executable; if publication is still in progress, use the releases page to check availability. Keep these version-independent download links in future README revisions.

## Run
For source execution:
```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```
Or download the Windows build artifact from Actions after a successful run. ADB is discovered automatically from a sibling platform-tools directory, an embedded directory, the app-managed folder, PATH or Android SDK. If missing, the ADB Setup tab opens Google's official download and license page and imports a user-selected Windows ZIP into %LOCALAPPDATA%/DroidBridge/platform-tools. No manual PATH changes. ADB then works offline. The public EXE does not redistribute Google's SDK binaries; the ZIP must be acquired by the user. For offline portable use, place your own extracted platform-tools folder next to the EXE, preserving all notices. USB drivers may still be required.

## Features
- USB and Android 11+ wireless debugging pairing/connection; explicit target selection.
- APK/XAPK/APKS extraction, CRC checks, manual selection and conservative filename-based ABI/DPI/language suggestions.
- Installed package list, filter, version details, uninstall confirmation, APK-only backup to APKS, restore through Installer.
- Local JSONL history, diagnostic output, system/light/dark themes, background operations.
- Windows CI tests and PyInstaller executable build.

## Limitations
Suggestions are not full bundletool TOC resolution: multi-variant APKS, dynamic features, and unusual split names require manual review. OBB-containing archives are rejected. CRC is not signature/malware verification. APK backups exclude private app data. Only use trusted packages/devices. Wireless pairing uses separate pairing and debugging ports; refresh devices after connecting. Uninstall may erase data. No root, downgrade or security bypass.
Physical Android testing and Windows GUI testing are pending. See TEST_PLAN.md.

## Tests
`python -m unittest -v`

## Download and portable setup
Use the GitHub Releases ZIP, extract all files, then run DroidBridge.exe. On a PC without ADB, right-click Setup-ADB.ps1 and run with PowerShell, or open PowerShell in the extracted folder and run `powershell -NoProfile -ExecutionPolicy Bypass -File .\\Setup-ADB.ps1`. Review Google's terms before accepting. This downloads the official ADB binaries and notices beside the EXE for personal use; no public redistribution of unreviewed SDK binaries. The folder is then portable and offline-capable. The build runs a compiled GUI smoke test; this does not test an Android device.

## Interface
Compact navigation rail, split application browser and contextual package details, collapsible diagnostics, light/dark/system themes. Package list displays Android identifiers; real application labels and icons are not implemented yet.

## Updates
Install 0.4.0 once from Releases (ZIP or standalone EXE). Future stable releases publish DroidBridge.exe and its SHA-256 file. The Updates page checks GitHub and offers an explicit install. A fixed PowerShell helper waits for exit, verifies the checksum again, smoke-tests the new EXE, replaces it, automatically launches it with a clean environment, and waits for GUI readiness confirmation. The old EXE is retained as .previous. If necessary close the application and restore that file manually. No delta updates yet; the EXE is still roughly the size of the ZIP. Checksums detect corruption, not compromise of the release publisher; binaries are unsigned. The folder must be writable. Physical replacement testing remains pending.

## Visual refresh
Segoe UI typography, compact buttons with hover/pressed/focus/disabled states, labeled vector navigation, cyan accent, supplied DroidBridge brand icon, and compact ADB actions. The supplied icon is stored in assets/DroidBridge.webp at 96 px and converted to a multi-size ICO during Windows builds.

## Restart recovery (0.5.1)
If a previous updater reports a missing Python DLL in a temporary _MEI directory, close the error and launch the EXE directly from Explorer. If needed, download the latest standalone EXE using the link above and replace only the closed executable. The updater now requests a fresh PyInstaller environment and waits for the old bootloader to exit. A frozen subprocess restart smoke test is included in CI. The full in-place replacement still requires physical testing.

## Persistent runtime edition (0.5.2)
If the standalone EXE fails to load Python DLLs from _MEI, download DroidBridge-Folder.zip, extract the whole folder, and launch DroidBridge.exe beside _internal. Do not move the EXE away from _internal. This edition does not extract Python into TEMP. Folder edition updates require the full folder ZIP; use the Releases link in the Updates page. The standalone updater now strips stale runtime variables and since 0.5.4 automatically relaunches with a readiness handshake. ADB and history settings remain independent of the runtime. Full updater and physical testing are still pending.

## Installation and history (0.5.3)
Installation now requires Android's explicit Success response, displays a completion dialog, and prevents repeat installation of the same selected package on the same device until a package is loaded again. Failed operations can be retried. History uses status icons, local timestamps, search, status filters and selectable diagnostic details. Existing JSONL records are retained. Physical testing is pending.

## Automatic restart (0.5.4)
The standalone updater waits for the old bootloader and application, verifies and smoke-tests the staged executable, replaces it, launches the new copy with a clean environment, and waits for a unique readiness token from the GUI event loop. If startup fails it attempts to stop the new process tree, restore the previous executable and launch it. See the adjacent .update.log for results. CI exercises actual replacement on copies of the same built executable; physical testing and different-version rollback testing are still needed. The folder edition still requires a full-folder download. Upgrading from 0.5.2/0.5.3 uses the old updater once, so reopen manually one last time.

## History refinement (0.5.5)
The diagnostic details panel is hidden initially and when entering History or refreshing/filtering the records. Clicking or activating an operation reveals its details. Compact rows give more room to the history list.

## Updater compatibility (0.5.6)
Build 13 exposed a missing Get-FileHash cmdlet in the Windows PowerShell helper. The helper now uses .NET SHA-256 directly and discards inherited PowerShell module paths. The executable replacement integration test remains required before release.

## Cross-version update verification (0.5.7)
The release pipeline tests the actual published 0.5.6 executable replacing itself with the new build and receiving the GUI readiness token. Successful normal restart displays an updated-successfully status. This is an integration-mode test; normal startup on a user's PC and automatic rollback remain separate acceptance tests.

## Windows identity and icon (0.5.8)
The simplified monochrome loader is now the application and executable icon. Windows version resources identify the product as DroidBridge. The actual executable must retain its .exe extension; the optional Create-Shortcut.ps1 script creates a desktop shortcut named DroidBridge which continues pointing to the same file after in-place updates. Windows SmartScreen/Open File security prompts may appear for unsigned executables; metadata and shortcuts do not eliminate them. Trusted Authenticode signing is a separate release requirement. No security settings are disabled. Automatic restart is retained.

## Project policies

- [Contributing](CONTRIBUTING.md) — development, device-safety and test requirements.
- [Security](SECURITY.md) — private reporting and device-data handling.
- [Physical acceptance tests](TEST_PLAN.md) — Windows and Android verification scenarios.

## Licensing

There is currently no `LICENSE` file at the repository root. Do not assume that the application source is licensed for redistribution, modification or commercial reuse. ADB/platform-tools are separately licensed Google components and are not included in the public executable; users must obtain them under Google's terms. Add an explicit project licence before external source distribution.
