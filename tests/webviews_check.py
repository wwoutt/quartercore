# Makes the widgets with a web view while QtWebEngine is missing, with the stand-ins
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Run by tests/test_webviews.py in its own process. Prints one JSON line.
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_QUICK_CONTROLS_STYLE"] = "Fusion"
sys.modules["PySide6.QtWebEngineQuick"] = None      # as if it isn't installed
from PySide6.QtCore import QObject, QUrl
from PySide6.QtQml import QQmlApplicationEngine, QQmlComponent
from PySide6.QtWidgets import QApplication
from quartercore import webviews
result = {"started": webviews.initialize()}
app = QApplication([])
engine = QQmlApplicationEngine()
webviews.prepare(engine, result["started"])
for name in ("CustomWidget", "WebPageWidget"):
    component = QQmlComponent(engine, QUrl.fromLocalFile(os.path.join(ROOT, "quartercore", "qml", "edge", name + ".qml")))
    made = component.create()
    kinds = {c.metaObject().className().split("_QML")[0] for c in made.findChildren(QObject)} if made else set()
    result[name] = component.errorString() or sorted(k for k in kinds if "WebEngine" in k)
print(json.dumps(result))
sys.stdout.flush()
os._exit(0)
