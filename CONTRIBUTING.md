# Contributing to DroidBridge

Thanks for helping improve DroidBridge, a Windows desktop utility for managing Android packages through ADB.

## Before opening a change
- Search existing issues and pull requests for duplicates.
- For defects, include Windows version, DroidBridge version, Python/runtime details when relevant, ADB version, device/Android version, exact steps, expected behavior and observed behavior.
- Remove serial numbers, usernames, local paths, package contents and other private information from logs and screenshots.
- Never attach APKs, backups, signing keys, device dumps or personal data.

## Development setup
Use Python 3.13 on Windows where possible:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest -v
```

Run the application with `python main.py`. ADB is an external Android platform tool; use Google's official distribution and review its terms.

## Pull request expectations
- Keep changes focused and preserve existing behavior unless a change is explicitly intended.
- Add or update regression tests for behavior changes.
- Run `python -m unittest -v` and `python -m compileall main.py core.py advanced.py adb_runtime.py appearance.py updater.py history_ui.py`.
- For packaging/updater changes, describe the Windows CI coverage and any physical-device checks still outstanding.
- Document user-visible changes and limitations.

## Safety
Do not add code that bypasses Android security, device authorization, package signatures, DRM, or user consent. Destructive operations must remain explicit and clearly explained.

By contributing, you confirm that you have the right to submit the work under the repository's applicable licensing terms. The repository owner must clarify the project source licence before external contributions are accepted.