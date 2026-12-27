# Quartercore: web views (QtWebEngine) for own HTML widgets and web pages, when installed
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later

from pathlib import Path

STAND_INS = Path(__file__).resolve().parent / "qml-nowebengine"


def initialize():
    """Starts QtWebEngine, which must happen before the application. False when it isn't installed."""
    try:
        from PySide6.QtWebEngineQuick import QtWebEngineQuick
    except ImportError:
        return False
    QtWebEngineQuick.initialize()
    return True


def prepare(engine, web_views):
    """Without QtWebEngine the window gets empty stand-ins, so it still opens."""
    if not web_views:
        engine.addImportPath(str(STAND_INS))
