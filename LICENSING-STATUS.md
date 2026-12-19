# Licensing status

**Original-source licence: MIT.**

## Original DroidBridge code

Original DroidBridge source code and project documentation in this repository are licensed under the MIT License. See [LICENSE](LICENSE). This licence does not cover third-party dependencies, ADB/platform-tools, Android packages, or user-provided content.

## PySide6 / Qt runtime

DroidBridge uses PySide6. Qt for Python is offered under LGPLv3, GPLv3, or a commercial licence. The project selects the LGPLv3 option for the PySide6 components it uses, subject to meeting the LGPL requirements. The complete LGPLv3 text is included in [LGPL-3](LGPL-3), and the component inventory is in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

The project must retain the LGPL notice and licence in every binary distribution, provide applicable corresponding source for the Qt/PySide6 libraries and modifications, and preserve users' rights to replace/relink those libraries. The persistent-runtime package must keep the relevant Qt DLLs replaceable. The one-file EXE must not be distributed as LGPL-compliant until its actual packaging and user relinking rights have been verified.

## Release automation gate

The workflow will publish/update a public release only when the repository Actions variable `DROIDBRIDGE_LGPL_COMPLIANCE_VERIFIED` is explicitly set to `true`. Set it only after the final package layout, LGPL notices, corresponding source and user replacement/relinking rights have been reviewed. CI tests may run without this variable; public release publication remains disabled otherwise.

## ADB / platform-tools

The public release does not bundle Google's platform-tools. Users acquire the official archive themselves and must retain its notices. See the third-party notices.

The original-source licence is now explicit. Binary redistribution still requires a release-by-release check of the actual PySide6 packaging and notices. This file is a project record, not legal advice.
