# Quartercore: the look of the buttons and lists: KDE's own when it is there, otherwise Fusion
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later

import os
from pathlib import Path

from PySide6.QtCore import QLibraryInfo


def import_folders(environ=os.environ):
    """The folders where Qt looks for QML modules."""
    own = [p for name in ("QML_IMPORT_PATH", "QML2_IMPORT_PATH") for p in environ.get(name, "").split(os.pathsep) if p]
    return own + [QLibraryInfo.path(QLibraryInfo.LibraryPath.QmlImportsPath)]


def pick(folders):
    """Qt has no fallback for a style that is missing altogether: the window would not open."""
    if any((Path(folder) / "org" / "kde" / "desktop" / "qmldir").is_file() for folder in folders):
        return "org.kde.desktop"
    return "Fusion"
