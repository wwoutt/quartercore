# The window with all widgets (qml/WidgetBrowser.qml) with simulated mouse and key events
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Run by tests/test_widgetbrowser.py in its own process, offscreen; the store is a fake, nothing is
# fetched or installed. With a file name it only saves a picture: widgetbrowser_check.py [file] [language] [group]
import os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_QUICK_CONTROLS_STYLE"] = "Fusion"
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ.update(LC_ALL="C.UTF-8", LANGUAGE="en")
import PySide6.QtQuick  # noqa: F401 (gives the window its real type)
from PySide6.QtCore import Property, QObject, QPointF, Qt, QUrl, Signal, Slot
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from quartercore import i18n, widgetcatalog
from quartercore.edgeeditor import WIDGET_NAMES

CATALOG = [{"id": "status", "ref": "status", "name": "System status", "description": "Uptime", "author": "wwoutt",
            "runsCode": True, "installed": True, "update": True},
           {"id": "rates", "ref": "rates", "name": "Exchange rates", "description": "Euro", "author": "wwoutt",
            "installed": False},
           {"id": "home", "ref": "home", "name": "Home", "author": "wwoutt", "installed": False, "conflict": True}]
COMMUNITY = [{"id": "moon", "ref": "someone/moon", "name": "moon", "description": "A moon", "author": "someone",
              "stars": 3, "installed": False}]


class Fake(QObject):
    """backend, edgeEditor, customWidgets and appUpdates in one."""
    changed = Signal()
    storeListed = Signal(str, "QVariantList", str)
    storePreviewed = Signal("QVariantMap", str)
    storeDone = Signal(str, str, str)

    def __init__(self):
        super().__init__()
        self.calls, self.own, self.error = [], ["status", "home"], ""

    @Property("QVariantList", notify=changed)
    def available(self):
        return [{"id": k, "custom": "", "name": self.tr(WIDGET_NAMES[k]), "category": c, "description": self.tr(d),
                 "count": 2 if k == 2 else 0} for k, (c, d) in widgetcatalog.WIDGETS.items()] + [
            {"id": 0, "custom": o, "name": o.title(), "category": "own", "description": "Mine", "count": int(o == "home"),
             "removable": o != "home"} for o in self.own]

    @Property("QVariantList", constant=True)
    def categories(self):
        return [{"value": v, "name": self.tr(n)} for v, n in widgetcatalog.CATEGORIES]

    @Property("QVariantList", notify=changed)
    def widgets(self):
        return []

    @Property(bool, notify=changed)
    def busy(self):
        return False

    @Slot(int)
    def add(self, widget):
        self.calls.append(["add", widget])

    @Slot(str)
    def addCustom(self, widget):
        self.calls.append(["addCustom", widget])

    @Slot(str, str)
    def storeList(self, kind, query):
        self.calls.append(["list", kind, query])
        self.storeListed.emit(kind, [] if self.error else CATALOG if kind == "catalog" else COMMUNITY, self.error)

    @Slot(str, str)
    def storePreview(self, kind, ref):
        self.calls.append(["preview", kind, ref])
        self.storePreviewed.emit({"kind": kind, "ref": ref, "runsCode": True, "commit": "abc", "skipped": [],
                                  "manifest": {"name": ref}, "files": [{"name": "widget.html", "text": "<p>"}]}, "")

    @Slot(str, str, str, bool)
    def storeInstall(self, kind, ref, commit, confirmed):
        self.calls.append(["install", kind, ref, commit, confirmed])
        self.own.append("rates")
        self.changed.emit()
        self.storeDone.emit("install", "rates", "")

    @Slot(str)
    def storeUninstall(self, widget):
        self.calls.append(["uninstall", widget])

    @Slot(str, bool)
    def notify(self, text, ok):
        self.calls.append(["notify", text])


app = QApplication([])
args = sys.argv[1:] + [""] * 3
translator = i18n.JsonTranslator()
translator.set_language(args[1] or "en")
app.installTranslator(translator)
fake, warnings = Fake(), []
engine = QQmlApplicationEngine()
engine.warnings.connect(lambda found: warnings.extend(w.toString() for w in found))
for name in ("backend", "edgeEditor", "customWidgets", "appUpdates"):
    engine.rootContext().setContextProperty(name, fake)
engine.loadData(b"""import QtQuick; import QtQuick.Controls
ApplicationWindow { width: 1300; height: 900; visible: true; WidgetBrowser {} }""",
                QUrl.fromLocalFile(os.path.join(ROOT, "quartercore", "qml", "Check.qml")))
win = engine.rootObjects()[0]
browser = win.findChild(QObject, "widgetBrowser")
browser.metaObject().invokeMethod(browser, "open")
QTest.qWait(500)

if args[0]:
    if args[2]:
        browser.setProperty("group", args[2])
        QTest.qWait(300)
    win.grabWindow().save(args[0])
    print("\n".join(warnings))
    sys.exit(0)


def items(item=None):
    item = item or win.contentItem().parentItem() or win.contentItem()
    yield item
    for child in item.childItems():
        if child.isVisible():
            yield from items(child)


def card(name):
    def widget(item):
        value = item.property("widget")
        return value.toVariant() if hasattr(value, "toVariant") else value
    return next(i for i in items() if i.metaObject().className().startswith("WidgetCard") and widget(i)["name"] == name)


def click(text, inside=None):
    """The button with this text, in the card of a widget when "inside" names one."""
    root = card(inside) if inside else None
    found = next(i for i in items(root) if i.property("text") == text and i.metaObject().indexOfSignal("clicked()") >= 0)
    at = found.mapToScene(QPointF(found.width() / 2, found.height() / 2)).toPoint()
    QTest.mouseClick(win, Qt.LeftButton, Qt.NoModifier, at)
    QTest.qWait(150)


def shown():
    value = browser.property("shown")
    return [w["name"] for w in (value.toVariant() if hasattr(value, "toVariant") else value)]


def check(ok, what):
    if not ok:
        print("FAILED:", what, fake.calls[-4:], shown()[:6])
        sys.exit(1)


def reopen():
    browser.metaObject().invokeMethod(browser, "close")
    QTest.qWait(300)
    browser.metaObject().invokeMethod(browser, "open")
    QTest.qWait(400)
    fake.calls.clear()


names = shown()
check(len(names) == len(WIDGET_NAMES) + 3, "built-in, own and store widgets together")
check("Exchange rates" in names and names.count("Home") == 1, "a store widget with the name of an own one shows once")
click("Gaming")
check("FPS" in shown() and "Weather" not in shown(), "a group")
click("Add", "FPS")
check(fake.calls[-1] == ["add", 51], "add a built-in widget")
check(not browser.property("opened"), "closed after adding")

reopen()
for key in "weather":
    QTest.keyClick(win, key)
QTest.qWait(150)
check(shown() == ["Weather"], "search")
QTest.keyClick(win, Qt.Key_Return)
QTest.qWait(150)
check(fake.calls[-1] == ["add", 2], "Enter adds the first one")

reopen()
click("Own and from the store")
check(shown() == ["Exchange rates", "Home", "Status"], "own widgets and the store")
check(all(i.property("text") != "Add" for i in items(card("Home"))), "an own widget fits in once")
click("View and install", "Exchange rates")
check(fake.calls[-1] == ["preview", "catalog", "rates"], "the code first")
click("Install")
check(fake.calls[-1][0] == "preview", "not without the confirmation")
click("I have read the code and trust this widget")
click("Install")
check(["install", "catalog", "rates", "abc", True] in fake.calls, "install")
check(browser.property("group") == "own", "ready to add")
click("Add", "Rates")
check(fake.calls[-1] == ["addCustom", "rates"], "add an own widget")

reopen()
check(all(c[1] != "community" for c in fake.calls), "no request to the community by itself")
click("Community (not reviewed)")
check(fake.calls[-1] == ["list", "community", ""] and shown() == ["moon"], "the community")
click("View and install", "moon")
check(fake.calls[-1] == ["preview", "community", "someone/moon"], "preview of the community")

fake.error = "offline"
reopen()
fake.storeListed.emit("catalog", [], "offline")
QTest.qWait(100)
check(len(shown()) == len(WIDGET_NAMES) + 3, "without internet the installed widgets stay")
check(not warnings, warnings)
print("ok")
