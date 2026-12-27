# The cooler page with simulated mouse and key events
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Run by tests/test_cooler.py in its own process, offscreen; the requests are recorded, nothing
# is sent. With a file name it only saves a picture: cooler_check.py [file] [language] [template] [light]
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
from PySide6.QtQml import QQmlApplicationEngine, QQmlExpression
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from fake_openlinkhub import initial_cooler, initial_profiles
from quartercore import i18n
from quartercore.cooler import TEMPLATES, Cooler, cooler_view


class Backend(QObject):
    activeChanged = Signal()
    notify = Signal(str, bool)

    def __init__(self):
        super().__init__()
        self.sent, self.view = [], {}

    @Property("QVariantMap", notify=activeChanged)
    def active(self):
        return self.view

    def show(self, template):
        self.view = dict(cooler_view(initial_cooler(template), initial_profiles()), page="cooler")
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
cooler = Cooler(backend)
warnings = []
engine = QQmlApplicationEngine()
engine.warnings.connect(lambda found: warnings.extend(w.toString() for w in found))
engine.rootContext().setContextProperty("backend", backend)
engine.rootContext().setContextProperty("coolerDevice", cooler)
backend.show(args[2] or "ccxt.html")
engine.loadData(b"""import QtQuick; import QtQuick.Controls
ApplicationWindow { width: 1100; height: 1000; visible: true; CoolerPage { anchors.fill: parent } }""",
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
    click(named("options" + args[3]))
if args[0]:
    win.grabWindow().save(args[0])
    os._exit(0)

drawn = 0
for template in TEMPLATES:
    backend.show(template)
    drawn += named("speed0") is not None
backend.show("elite.html")
speed = named("speed1")
click(speed)
backend.show("elite.html")          # the reload that comes every two seconds
open_menu = QQmlExpression(engine.rootContext(), speed, "popup.opened").evaluate()[0]
speeds = speed.property("model")
target = (speeds.toVariant() if hasattr(speeds, "toVariant") else speeds).index("Performance")
for _ in range(abs(target - speed.property("currentIndex"))):
    QTest.keyClick(win, Qt.Key_Down if target > speed.property("currentIndex") else Qt.Key_Up)
QTest.keyClick(win, Qt.Key_Return)
QTest.qWait(250)
backend.show("cduo.html")
click(named("options1"))
click(button("Own number of LEDs"))
backend.show("cduo.html")           # doesn't undo the edits in the dialog
leds = find(win.contentItem(), lambda c: c.objectName() == "leds")
leds.forceActiveFocus()
QTest.keyClick(win, Qt.Key_Up)
QTest.qWait(50)
click(button("Save"))
print(json.dumps({"drawn": drawn, "menuStaysOpen": open_menu, "sent": backend.sent, "warnings": warnings}), flush=True)
os._exit(0)
