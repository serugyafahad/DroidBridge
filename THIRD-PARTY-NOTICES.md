# Third-party notices

This file covers third-party components used by or distributed with DroidBridge. The MIT licence in `LICENSE` applies only to original DroidBridge source and documentation owned by the project author. It does not relicense dependencies, Android platform-tools, device packages, or other third-party material.

## PySide6 / Qt for Python

DroidBridge uses PySide6. Qt for Python is offered under LGPLv3, GPLv3, or a commercial licence. This project intends to rely on the LGPLv3 option for the PySide6 components used by the application, not the GPL-only or commercial option.

- Component: PySide6 / Qt for Python
- Upstream: https://doc.qt.io/qtforpython-6/
- Licence information: https://doc.qt.io/qtforpython-6/licenses.html
- LGPLv3 text: [LGPL-3](LGPL-3)
- Project source: https://code.qt.io/cgit/pyside/pyside-setup.git/

The application uses the PySide6 package through its runtime libraries. When redistributing a packaged application, retain the LGPL notice and licence text, provide the applicable corresponding source for the Qt/PySide6 libraries and modifications, and preserve users' rights to replace or relink the LGPL libraries as required by the licence. The folder distribution must keep the relevant Qt DLLs replaceable. Do not claim compliance for a one-file package until the actual distribution has been checked against those requirements.

## Android platform-tools / ADB

DroidBridge does not bundle Google's Android SDK platform-tools in the public releases. Users download the official platform-tools archive themselves and review Google's current terms and notices. Do not redistribute a downloaded platform-tools archive unless its terms and required notices have been reviewed.

- Official download and terms: https://developer.android.com/tools/releases/platform-tools

## Build-time tools

PyInstaller and Pillow are used by the Windows build workflow. Their own licence terms apply to those tools; they are not relicensed by DroidBridge's MIT licence. Review and retain their notices if their code or files are included in a distribution.

## Scope

This notice is a project inventory, not a complete software bill of materials or legal opinion. Check the actual contents of every release archive and update this file whenever bundled components or versions change.
