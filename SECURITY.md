# Security Policy

## Scope
DroidBridge manages Android devices through ADB and handles APK/XAPK/APKS archives. Relevant reports include unsafe archive extraction, command construction, device-target confusion, package install/restore/uninstall behavior, local history exposure, updater integrity and bundled dependency issues.

## Reporting
Use GitHub's **Report a vulnerability** feature for private reports when available. Never publish ADB pairing codes, device serials, private package lists, personal backups, private app data or unredacted diagnostics. If private reporting is unavailable, open a minimal issue requesting a private contact route.

Include the affected commit, Windows version, ADB version, device/Android version where safe, impact and a sanitized reproduction. Allow time for investigation before public disclosure.

## Device safety
Test only on devices and packages you own or are authorized to manage. Do not attempt root, downgrade or Android security-bypass behavior. Treat APK backups as application packages only; they do not contain private app data.
