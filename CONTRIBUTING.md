# Contributing to DroidBridge

DroidBridge is a Windows desktop utility for managing Android devices and application packages through ADB. Contributions must be conservative around installation, backup and uninstall operations: the selected device and package must always be clear to the user.

## Development and tests

Create a virtual environment, install the project dependencies and run the application:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Run the automated test suite:

```powershell
.\.venv\Scripts\python.exe -m unittest -v
```

Read [TEST_PLAN.md](TEST_PLAN.md) for physical Windows/Android acceptance scenarios. Automated tests and a successful executable build do not replace testing against real devices.

## Safety and reliability requirements

- Require explicit target-device selection for actions that change device state.
- Keep uninstall, restore and other destructive actions behind clear confirmation.
- Never add root, downgrade or Android security-bypass behavior.
- Treat archive CRC checks as corruption checks, not malware or signature verification.
- Keep APK backup limitations clear; package files do not include private application data.
- Preserve diagnostic information without exposing credentials or private device data.
- Do not silently download or redistribute Android SDK / platform-tools binaries. Preserve upstream licenses and notices.
- Keep update operations explicit, checksum-verified and recoverable.

## Pull request checklist

- [ ] Automated tests pass.
- [ ] Error paths are tested, including disconnected devices and malformed archives.
- [ ] The selected device is unambiguous before an operation starts.
- [ ] Destructive actions have confirmation and useful feedback.
- [ ] Update and recovery paths are not weakened.
- [ ] Physical acceptance steps are added or updated when device behavior changes.
- [ ] No bundled third-party binaries or license notices are changed without review.

Report security issues privately to the repository maintainer rather than publishing exploit details in a public issue.
