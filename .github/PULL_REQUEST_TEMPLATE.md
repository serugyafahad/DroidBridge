## Summary
<!-- Android-device workflow and user value. -->

## Scope
- [ ] ADB discovery / connection
- [ ] APK / XAPK / APKS handling
- [ ] Install / restore / uninstall
- [ ] Backup / history / diagnostics
- [ ] Windows UI / packaging
- [ ] Update / recovery
- [ ] Documentation

## Verification
- [ ] `python -m unittest -v`
- [ ] Windows GUI smoke test where relevant
- [ ] Physical device acceptance steps updated in TEST_PLAN.md
- [ ] Multiple connected devices tested if target selection changed

## Safety
- [ ] Target device is explicit before device-changing actions
- [ ] Destructive actions require clear confirmation
- [ ] No root, downgrade or Android security bypass
- [ ] ADB binaries and notices retain Google's terms/licensing
- [ ] Update checksum and rollback behavior preserved

## Evidence and known limitations
