# The page of lighting nodes, mats, stands and screens with simulated mouse events
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Run by tests/test_lightdevice.py in its own process, offscreen; the requests are recorded, nothing
# is sent. With a file name it only saves a picture: lightdevice_check.py [file] [language] [template] [button]
import json, os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_QUICK_CONTROLS_STYLE"] = "Fusion"
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ.update(LC_ALL="C.UTF-8", LANGUAGE="en")      # Qt names Save and Cancel in the system language
import PySide6.QtQuick  # noqa: F401 (gives the window its real type)
from PySide6.QtCore import Property, QObject, QPointF, Qt, QUrl, Signal, Slot
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from fake_openlinkhub import initial_light
from quartercore import i18n
from quartercore.lightdevice import TEMPLATES, LightDevice, light_device_view


class Backend(QObject):
    activeChanged = Signal()
    notify = Signal(str, bool)

    def __init__(self):
        super().__init__()
        self.sent, self.posts, self.view, self.api = [], [], {}, self

    def post(self, path, body, done):
        self.posts.append([path, body])
        done(True, {}, "")

    def _load_active(self, serial):
        pass

    @Property("QVariantMap", notify=activeChanged)
    def active(self):
        return self.view

    def show(self, template):
        self.view = dict(light_device_view(initial_light(template)), page="light")
        self.activeChanged.emit()
        QTest.qWait(150)

    def _change(self, path, body, method="post"):
        self.sent.append([path, body])

    @Slot(str)
    def openInBrowser(self, serial):
        pass


app = QApplication([])
args = sys.argv[1:] + [""] * 4
translator = i18n.JsonTranslator()
translator.set_language(args[1] or "en")
app.installTranslator(translator)
backend = Backend()
light_device = LightDevice(backend)
warnings = []
engine = QQmlApplicationEngine()
engine.warnings.connect(lambda found: warnings.extend(w.toString() for w in found))
engine.rootContext().setContextProperty("backend", backend)
engine.rootContext().setContextProperty("lightDevice", light_device)
backend.show(args[2] or "lnpro.html")
engine.loadData(b"""import QtQuick; import QtQuick.Controls
ApplicationWindow { width: 1100; height: 1000; visible: true; LightDevicePage { anchors.fill: parent } }""",
                QUrl.fromLocalFile(os.path.join(ROOT, "quartercore", "qml", "Check.qml")))
win = engine.rootObjects()[0]
QTest.qWait(400)


def find(item, wanted):
    for child in item.childItems():
        found = child if wanted(child) else find(child, wanted)
        if found:
            return found


def named(name):
    return find(win.contentItem(), lambda c: c.objectName() == name)


def button(text):
    return find(win.contentItem(), lambda c: str(c.property("text")).replace("&", "") == text and c.isVisible()
                and ("Button" in c.metaObject().className() or "Switch" in c.metaObject().className()))


def click(item):
    spot = item.mapToScene(QPointF(item.width() / 2, item.height() / 2)).toPoint()
    QTest.mouseClick(win, Qt.LeftButton, Qt.NoModifier, spot)
    QTest.qWait(250)


if args[3]:
    click(named(args[3]))
if args[0]:
    win.grabWindow().save(args[0])
    os._exit(0)

drawn = []
for template in TEMPLATES:
    backend.show(template)
    if find(win.contentItem(), lambda c: c.property("text") == backend.view["product"]):
        drawn.append(template)
backend.show("mm800.html")
zone = named("zone13")
zone.picked.emit("#ff8000")         # what the colour window answers
backend.show("lt100.html")
click(named("hardwareOptions"))
click(named("alternate"))
backend.show("lt100.html")          # doesn't undo the edits in the dialog
click(button("Save"))
backend.show("st100.html")
band = named("band1")
spot = band.mapToScene(QPointF(band.width() / 2, band.height() / 2)).toPoint()
QTest.mousePress(win, Qt.LeftButton, Qt.NoModifier, spot)
QTest.mouseMove(win, spot + QPointF(0, -60).toPoint())
backend.show("st100.html")          # halfway the drag
QTest.mouseMove(win, spot + QPointF(0, -150).toPoint())
QTest.mouseRelease(win, Qt.LeftButton, Qt.NoModifier, spot + QPointF(0, -150).toPoint())
QTest.qWait(100)
click(find(win.contentItem(), lambda c: c.objectName() == "saveEqualizer"))
backend.show("mm800.html")
zone = named("zone13")
click(zone)                         # opens the colour window
backend.show("mm800.html")          # the reload that comes every two seconds
still = named("zone13") == zone
print(json.dumps({"drawn": drawn, "pickerStaysOpen": still, "posts": backend.posts, "sent": backend.sent,
                  "warnings": warnings}), flush=True)
os._exit(0)
