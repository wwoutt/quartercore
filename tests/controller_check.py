# The controller page with simulated mouse events
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Run by tests/test_controller.py in its own process, offscreen; the requests are recorded,
# nothing is sent. With a file name it only saves a picture. Prints one JSON line.
import json, os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_QUICK_CONTROLS_STYLE"] = "Fusion"
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
from PySide6.QtCore import Property, QObject, QPoint, QPointF, Qt, QUrl, Signal, Slot
from PySide6.QtQml import QQmlApplicationEngine, QQmlExpression
from PySide6.QtQuick import QQuickWindow  # noqa: F401 (gives the window its real type)
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from fake_openlinkhub import INPUT_KEYS, MEDIA_KEYS, MOUSE_BUTTONS, initial_controller
from quartercore import i18n
from quartercore.controller import Controller, controller_view


class Api:
    def get(self, path, done):
        data = {"/api/input/media": MEDIA_KEYS, "/api/input/keyboard": INPUT_KEYS, "/api/input/mouse": MOUSE_BUTTONS,
                "/api/input/controller": {"134": {"Name": "(Controller) L2"}}}.get(path, {})
        done(True, {"data": data}, None)


class Backend(QObject):
    activeChanged = Signal()
    notify = Signal(str, bool)

    def __init__(self):
        super().__init__()
        self.api, self.sent, self.view = Api(), [], {}

    @Property("QVariantMap", notify=activeChanged)
    def active(self):
        return self.view

    def show(self, **changes):
        self.view = dict(controller_view(initial_controller()), page="controller", **changes)
        self.activeChanged.emit()

    def _change(self, path, body, method="post"):
        self.sent.append(body)

    @Slot(str)
    def openInBrowser(self, serial):
        pass


app = QApplication([])
picture = sys.argv[1] if len(sys.argv) > 1 else ""
translator = i18n.JsonTranslator()
translator.set_language(sys.argv[2] if len(sys.argv) > 2 else "en")
app.installTranslator(translator)
backend = Backend()
controller = Controller(backend)
backend.show()
warnings = []
engine = QQmlApplicationEngine()
engine.warnings.connect(lambda found: warnings.extend(w.toString() for w in found))
engine.rootContext().setContextProperty("backend", backend)
engine.rootContext().setContextProperty("controllerDevice", controller)
engine.loadData(b"""import QtQuick; import QtQuick.Controls
ApplicationWindow { width: 1100; height: 1900; visible: true; ControllerPage { anchors.fill: parent } }""",
                QUrl.fromLocalFile(os.path.join(ROOT, "quartercore", "qml", "Check.qml")))
win = engine.rootObjects()[0]
QTest.qWait(500)
if picture:
    win.grabWindow().save(picture)
    os._exit(0)


def find(item, name):
    for child in item.childItems():
        found = child if child.objectName() == name else find(child, name)
        if found:
            return found


curve = find(win.contentItem(), "curve0")
canvas = next(c for c in curve.childItems() if c.metaObject().className().startswith("QQuickCanvas"))
MARGIN = 44


def spot(x, y):
    p = canvas.mapToScene(QPointF(MARGIN + x / 100 * (canvas.width() - 2 * MARGIN),
                                  canvas.height() - MARGIN - y / 100 * (canvas.height() - 2 * MARGIN)))
    return QPoint(round(p.x()), round(p.y()))


def drag(start, end):
    QTest.mousePress(win, Qt.LeftButton, Qt.NoModifier, spot(*start))
    for i in range(1, 6):
        QTest.mouseMove(win, spot(*(a + (b - a) * i / 5 for a, b in zip(start, end))), 10)
    QTest.mouseRelease(win, Qt.LeftButton, Qt.NoModifier, spot(*end))
    QTest.qWait(50)


def heights():
    work = curve.property("work")
    return [round(p["y"]) for p in (work.toVariant() if hasattr(work, "toVariant") else work)]


result = {}
drag((20, 20), (35, 60))
result["dragged"] = [5 * round(y / 5) for y in heights()]
drag((100, 100), (100, 50))
QTest.qWait(1200)           # nothing to drag there, so the page scrolled: let it come to rest
result["end"] = [5 * round(y / 5) for y in heights()]
backend.show(battery=50)
QTest.qWait(50)
result["kept"] = [5 * round(y / 5) for y in heights()]


def save_button(item):
    for child in item.childItems():
        if child.property("text") == "Save" and child.metaObject().className().startswith("Button"):
            return child
        found = save_button(child)
        if found:
            return found


button = save_button(curve)
QTest.mouseClick(win, Qt.LeftButton, Qt.NoModifier, button.mapToScene(QPointF(button.width() / 2, button.height() / 2)).toPoint())
for body in backend.sent:
    for p in body["curveData"]:
        p["y"] = 5 * round(p["y"] / 5)
engine.rootContext().setContextProperty("form", {"type": 4, "value": 134})
QQmlExpression(engine.rootContext(), win, "controllerDevice.setButton(backend.active.buttons[4].keyId, form)").evaluate()
drag((40, 40), (40, 90))
backend.show(userProfile="game")
QTest.qWait(50)
result.update(otherProfile=heights(), sent=backend.sent, warnings=warnings)
print(json.dumps(result), flush=True)
os._exit(0)
