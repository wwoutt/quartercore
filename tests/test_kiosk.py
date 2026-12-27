# Tests for pages, copies, the grid, undo, backups, sharing, the kiosk screen, night mode and warnings
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Run: python3 -m unittest discover -s tests

import json
import os
import stat
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

import fake_openlinkhub
import test_edge
from PySide6.QtCore import QCoreApplication, QObject, QSettings, QSize, QUrl, Signal
from test_backend import wait

from quartercore import alerts, edgelayout as store, kiosk, layoutfiles as files, localsystem
from quartercore.backend import Backend
from quartercore.edge import Edge, widget_settings
from quartercore.edgeeditor import EdgeEditor
from quartercore.settings import Settings


def item(widget_id, x, y, w=4, h=4, **more):
    return dict({"widgetId": widget_id, "x": x, "y": y, "w": w, "h": h, "hidden": False,
                 "settings": widget_settings(widget_id)}, **more)


def layout(items, columns=24, rows=12, pages=1):
    return {"version": 1, "columns": columns, "rows": rows, "pages": [store.new_page() for _ in range(pages)],
            "items": items}


class LayoutTest(unittest.TestCase):
    def test_old_file_has_one_page(self):
        found = store.parse({"version": 1, "columns": 24, "rows": 12, "items": [item(1, 0, 0), item(1, 4, 0)]})
        self.assertEqual((len(found["pages"]), len(found["items"])), (1, 1))        # the same widget twice: once

    def test_copies_and_pages_survive_a_file(self):
        saved = layout([item(2, 0, 0), item(2, 4, 0, copy=2), item(2, 0, 0, copy=3, page=1)], pages=2)
        found = store.parse(json.loads(json.dumps(saved)))
        self.assertEqual([store.item_key(i) for i in found["items"]], ["widget:2", "widget:2#2", "widget:2#3"])
        self.assertEqual(found, saved)

    def test_strange_files(self):
        found = store.parse({"columns": "x", "rows": 9999, "pages": [{"when": "always", "from": "25:00"}, 3],
                             "items": [item(1, 0, 0, page=9), item(3, 0, 0, page="a"), dict(item(4, 0, 0), settings=[])]})
        self.assertEqual((found["columns"], found["rows"], len(found["pages"])), (24, 80, 2))
        self.assertEqual(found["pages"][0], store.new_page())
        self.assertEqual([i.get("page") for i in found["items"]], [1, None, None])
        wrong = item(1, 0, 0)
        wrong["settings"]["template"] = "xeneon-shortcuts"
        self.assertEqual(store.parse({"items": [wrong]})["items"][0]["settings"]["template"],
                         widget_settings(1)["template"])

    def test_pages_do_not_overlap(self):
        a, b = item(1, 0, 0), item(3, 0, 0, page=1)
        self.assertTrue(store.fits(b, [a]))
        self.assertFalse(store.fits(dict(b, page=0), [a]))

    def test_grid_for_screens(self):
        self.assertEqual(store.grid_for(2560, 720), (24, 12))
        self.assertEqual(store.grid_for(1920, 1080), (18, 18))
        self.assertEqual(store.grid_for(800, 480), (8, 8))

    def test_reflow_loses_nothing(self):
        before = store.default_layout()
        for size in ((18, 18), (8, 8), (7, 43), (24, 12), (2, 2)):
            after = store.reflow(before, *size)
            self.assertEqual([i["widgetId"] for i in after["items"]], [i["widgetId"] for i in before["items"]])
            placed = []
            for i in after["items"]:
                if not i["hidden"]:
                    self.assertTrue(store.fits(i, placed, size), (size, i))
                    self.assertLess(i.get("page") or 0, len(after["pages"]))
                placed.append(i)
        self.assertEqual(store.reflow(before, 24, 12), before)
        self.assertGreater(len(store.reflow(before, 8, 8)["pages"]), 1)


class FilesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "xeneon-edge.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_backups_keep_ten(self):
        start = datetime(2026, 12, 27, 10, 0, 0)
        self.assertIsNone(files.make_backup(self.path))
        for n in range(13):
            store.save(layout([item(1, n, 0)]), self.path)
            files.make_backup(self.path, start + timedelta(minutes=n))
        files.make_backup(self.path, start + timedelta(hours=1))        # nothing changed: no new one
        found = files.backups(self.path)
        self.assertEqual((len(found), found[0]["time"]), (10, "27-12-2026 10:12:00"))
        self.assertEqual(files.load_backup(self.path, found[1]["file"])["items"][0]["x"], 11)
        self.assertIsNone(files.load_backup(self.path, "../xeneon-edge.json"))

    def test_only_for_the_user(self):
        store.save(layout([item(1, 0, 0)]), self.path)
        backup = files.make_backup(self.path)
        for path in (self.path, backup):
            self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)

    def test_sharing_leaves_out_what_is_personal(self):
        mail, buttons = item(72, 0, 0), item(77, 4, 0)
        mail["settings"].update(imapPassword="hunter2", imapUser="ann", dataColor="#123456", fontSize=50)
        buttons["settings"]["buttons"] = "Danger=cmd:rm"
        weather = item(2, 8, 0)
        weather["settings"].update(city="Utrecht", latitude=52.1, longitude=5.1)
        own = layout([mail, buttons, weather])
        self.assertTrue(files.personal(own))
        target = Path(self.tmp.name) / "share.json"
        files.export(own, target, True)
        text = target.read_text()
        for secret in ("hunter2", '"ann"', "Danger", "Utrecht", "52.1"):
            self.assertNotIn(secret, text)
        found = files.read_file(target)
        self.assertFalse(files.personal(found))
        self.assertEqual((found["items"][0]["settings"]["dataColor"], found["items"][0]["settings"]["fontSize"]),
                         ("#123456", 50))
        files.export(own, target, False)
        self.assertEqual(files.read_file(target), own)

    def test_no_widget_leaks_a_secret(self):
        for widget_id in store.WIDGET_DEFAULTS:
            one = item(widget_id, 0, 0)
            for field in store.fields(one["settings"]["template"]):
                if field["kind"] not in files.SAFE_KINDS or field.get("secret") \
                        or field["name"] in files.PLACE:
                    one["settings"][field["name"]] = "LEAK"
            self.assertNotIn("LEAK", json.dumps(files.looks_only(layout([one]))), widget_id)

    def test_bad_files(self):
        self.path.write_text("[1, 2")
        self.assertIsNone(files.read_file(self.path))
        self.path.write_text(json.dumps({"items": []}))
        self.assertIsNone(files.read_file(self.path))
        bad = item(1, 0, 0)
        bad["settings"]["textColor"] = "javascript:"
        self.path.write_text(json.dumps(layout([bad, item(3, 0, 0)])))
        found = files.read_file(self.path)
        self.assertEqual(found["items"][0]["settings"], widget_settings(1))
        self.assertTrue(found["items"][1]["hidden"])            # it was on top of the first


class EditorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance() or QCoreApplication([])

    def setUp(self):
        self.server, self.url, self.state = fake_openlinkhub.start()
        self.state.edge = None
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "xeneon-edge.json"
        self.backend = Backend(self.url)
        self.edge = Edge(self.backend, sensors=test_edge.FakeSensors, media=test_edge.FakeMedia(),
                         energy=test_edge.TEMP_ENERGY())
        self.edge.weather_url = self.url + "/weather"
        self.editor = EdgeEditor(self.backend, self.edge, path=self.path)

    def tearDown(self):
        self.edge.setActive(False)
        self.server.shutdown()
        self.tmp.cleanup()

    def keys(self, page=None):
        return [i["key"] for i in self.editor.items if page is None or i["page"] == page]

    def test_pages(self):
        ed = self.editor
        first = self.keys()
        ed.addPage()
        self.assertEqual((ed.page, len(ed.pages)), (1, 2))
        ed.add(2)                                               # the weather again, on the new page
        ed.add(2)
        self.assertEqual(self.keys(1), ["widget:2#2", "widget:2#3"])
        self.assertFalse(any(i["hidden"] for i in ed.items if i["page"] == 1))
        ed.setPageField(1, "name", "Home")
        ed.setPageField(1, "from", "nonsense")
        ed.setPageField(1, "when", "time")
        ed.moveToPage("widget:1", 1)
        self.assertIn("widget:1", self.keys(1))
        ed.save()
        self.assertFalse(ed.dirty)
        self.assertEqual([p["name"] for p in self.edge.pages], ["", "Home"])
        self.assertEqual(EdgeEditor(self.backend, self.edge, path=self.path).pages[1]["when"], "time")
        self.edge.showPage(1)
        ed.showPage(0)
        ed.removePage(0)                                        # the widgets of the other page move up
        self.assertEqual(self.keys(0), ["widget:1", "widget:2#2", "widget:2#3"])
        ed.save()
        self.assertEqual(self.edge.page, 0)
        ed.removePage(0)                                        # the last page stays
        self.assertEqual(len(ed.pages), 1)
        ed.undo()
        self.assertEqual(sorted(self.keys()), sorted(first + ["widget:2#2", "widget:2#3"]))

    def test_undo_and_redo(self):
        ed = self.editor
        start = [dict(i) for i in ed.items]
        size_before = ed._item("widget:1")["settings"]["fontSize"]
        self.assertFalse(ed.canUndo)
        ed.place("widget:1", 0, 0, 6, 3)
        for size in (30, 31, 32):                               # one field, right after each other: one step
            ed.setSetting("widget:1", "fontSize", size)
        ed.remove("widget:1")
        ed.undo()
        self.assertEqual(ed._item("widget:1")["settings"]["fontSize"], 32)
        ed.undo()
        self.assertEqual((ed._item("widget:1")["settings"]["fontSize"], ed._item("widget:1")["w"]), (size_before, 6))
        ed.undo()
        self.assertEqual(ed.items, start)
        self.assertFalse(ed.canUndo or ed.dirty)
        ed.redo()
        self.assertEqual(ed._item("widget:1")["w"], 6)
        ed.setHidden("widget:3", True)
        self.assertFalse(ed.canRedo)
        ed.revert()
        self.assertFalse(ed.dirty)
        ed.undo()                                               # also going back to the saved layout
        self.assertTrue(ed._item("widget:3")["hidden"])

    def test_duplicate_and_shared_source(self):
        ed = self.editor
        ed.addPage()
        ed.setSetting("widget:6", "dataColor", "#ff0000")
        ed.duplicate("widget:6")
        self.assertEqual((ed.selected, ed.selectedItem["settings"]["dataColor"]), ("widget:6#2", "#ff0000"))
        self.assertFalse(ed.sharesSource)
        ed.duplicate("widget:3")
        self.assertTrue(ed.sharesSource)
        ed.setSetting("widget:6#2", "dataColor", "#00ff00")
        self.assertEqual(ed._item("widget:6")["settings"]["dataColor"], "#ff0000")

    def test_fit_grid_and_backup(self):
        ed = self.editor
        ed.save()
        ed.fitGrid(18, 18)
        self.assertEqual((ed.columns, ed.rows, self.edge.columns), (18, 18, 24))
        self.assertTrue(ed.dirty)
        ed.save()
        self.assertEqual((self.edge.columns, self.edge.rows), (18, 18))
        self.assertEqual(len(ed.backups()), 1)
        ed.restoreBackup(ed.backups()[0]["file"])
        self.assertEqual(ed.columns, 24)
        ed.undo()
        self.assertEqual(ed.columns, 18)

    def test_import(self):
        ed = self.editor
        target = QUrl.fromLocalFile(str(Path(self.tmp.name) / "out.json"))
        ed.setSetting("widget:2", "city", "Utrecht")
        ed.exportLayout(target, False)
        ed.setSetting("widget:2", "city", "Delft")
        self.assertEqual(ed.readImport(target), "personal")
        ed.finishImport(False)
        self.assertNotIn(ed._item("widget:2")["settings"]["city"], ("Utrecht", "Delft"))
        ed.readImport(target)
        ed.finishImport(True)
        self.assertEqual(ed._item("widget:2")["settings"]["city"], "Utrecht")
        self.assertEqual(ed.readImport(QUrl.fromLocalFile("/nonexistent.json")), "bad")

    def test_two_weather_and_network_widgets_have_their_own_data(self):
        ed = self.editor
        ed.addPage()
        for widget_id in (2, 17, 17, 43, 43):
            ed.add(widget_id)
        ed.setSetting("widget:43#2", "services", "one")
        ed.save()
        self.edge.setActive(True)
        data = self.edge
        self.assertTrue(wait(lambda: all(data.data.get(k, {}).get("available") for k in ("widget:2", "widget:2#2")), 5000))
        self.assertTrue(wait(lambda: "services" in data.data["widget:43#2"] or
                             data.data["widget:43#2"].get("reason") == "noSystemd", 8000))
        if "services" in data.data["widget:43#2"]:
            self.assertEqual([s["name"] for s in data.data["widget:43#2"]["services"]], ["one"])

    def test_sound_widgets_only_listen_on_their_page(self):
        ed = self.editor
        ed.addPage()
        ed.add(84)
        ed.save()
        self.assertNotIn("xeneon-spectrum", self.edge._shown_templates())
        self.edge.showPage(1)
        self.assertIn("xeneon-spectrum", self.edge._shown_templates())


class FakeScreen:
    def __init__(self, name, width, height, model=""):
        self.values = name, QSize(width, height), model

    def name(self):
        return self.values[0]

    def size(self):
        return self.values[1]

    def model(self):
        return self.values[2]


class FakeApp(QObject):
    screenAdded = Signal(QObject)
    screenRemoved = Signal(QObject)

    def __init__(self, screens):
        super().__init__()
        self.found = screens

    def screens(self):
        return self.found


class FakeEdge:
    def __init__(self, pages):
        self.pages, self.page = pages, 0

    def showPage(self, page):
        self.page = page


class SettingsCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance() or QCoreApplication([])

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        QSettings.setPath(QSettings.Format.NativeFormat, QSettings.Scope.UserScope, self.tmp.name)
        self.settings = Settings()
        self.settings.store.clear()

    def tearDown(self):
        self.tmp.cleanup()


class KioskTest(SettingsCase):
    def make(self, pages=None, screens=None):
        self.now, self.gaming, self.time = "12:00", False, 100.0
        self.edge = FakeEdge(pages or [store.new_page()])
        self.screens = FakeApp(screens or [FakeScreen("DP-1", 2560, 1440, "Big"), FakeScreen("DP-2", 720, 2560)])
        return kiosk.Kiosk(self.settings, self.edge, self.screens, now=lambda: self.now,
                           gaming=lambda: self.gaming, clock=lambda: self.time)

    def test_screens(self):
        k = self.make()
        self.assertEqual(k.screen().name(), "DP-2")                     # the XENEON EDGE, turned
        self.assertTrue(k.onEdge)
        self.settings.kioskScreen = "DP-1"
        self.assertEqual((k.screen().name(), k.onEdge, k.fittingGrid), ("DP-1", False, {"columns": 24, "rows": 24}))
        self.settings.kioskZoom = 200
        self.assertEqual((k.screenWidth, k.fittingGrid), (1280, {"columns": 12, "rows": 12}))
        self.settings.kioskScreen = "HDMI-9"
        self.assertIsNone(k.screen())
        self.assertIn("HDMI-9", [s["value"] for s in k.screens])
        self.settings.kioskScreen = "window"
        self.assertEqual((k.windowed, k.fittingGrid), (True, {}))

    def test_night(self):
        self.assertTrue(kiosk.between("23:00", "07:00", "23:30") and kiosk.between("23:00", "07:00", "06:59"))
        self.assertFalse(kiosk.between("23:00", "07:00", "07:00") or kiosk.between("08:00", "08:00", "08:00"))
        k = self.make()
        self.settings.nightMode, self.settings.nightBrightness = True, 25
        self.assertEqual(k.shade, 0)
        self.now = "23:00"
        k.check()
        self.assertEqual(k.shade, 0.75)
        k.wake()
        self.assertEqual(k.shade, 0)
        self.time += 61
        self.assertEqual(k.shade, 0.75)
        self.now = "07:00"
        k.check()
        self.assertEqual(k.shade, 0)

    def test_pages_by_rule(self):
        pages = [store.new_page(), store.new_page("Work", "time", "09:00", "17:00"), store.new_page("Play", "game"),
                 store.new_page("Extra")]
        k = self.make(pages)
        self.now = "08:00"
        k.check()
        self.assertEqual(self.edge.page, 0)                             # not shown: nothing switches
        k.setShown(True)
        self.edge.page = 3
        self.now = "09:00"
        k.check()
        self.assertEqual(self.edge.page, 1)
        self.gaming = True
        k.check()
        self.assertEqual(self.edge.page, 2)                             # a game goes before the time
        self.gaming = False
        k.check()
        self.assertEqual(self.edge.page, 1)
        self.edge.page = 0                                              # swiped away: stays
        k.check()
        self.assertEqual(self.edge.page, 0)
        self.now = "17:00"
        k.check()
        self.assertEqual(self.edge.page, 0)
        self.gaming = True
        k.check()
        self.gaming = False
        k.check()
        self.assertEqual(self.edge.page, 0)                             # back where it was
        k.setShown(False)

    def test_wrong_values_in_the_settings_file(self):
        self.settings.store.setValue("kiosk/zoom", "big")
        self.settings.store.setValue("kiosk/nightFrom", "late")
        self.assertEqual((self.settings.kioskZoom, self.settings.nightFrom), (100, "23:00"))
        self.settings.nightTo = "99:99"
        self.assertEqual(self.settings.nightTo, "07:00")


class LocalTest(SettingsCase):
    def test_overview_without_openlinkhub(self):
        backend = Backend("http://127.0.0.1:9")
        shown = [True]
        local = localsystem.LocalSystem(sensors=test_edge.FakeSensors, visible=lambda: shown[0])
        backend.set_local(local)
        local.tick()
        self.assertEqual((backend.system["cpuTemp"], backend.system["gpuTemp"], backend.system["cpuLoad"]),
                         ("41.0 °C", "78.0 °C", 12.0))
        self.assertEqual(backend.system["storage"][0]["Model"], "Test SSD")
        backend._set_connected(True)
        self.assertEqual(backend.system, {})
        shown[0], local.values = False, {}
        local.tick()
        self.assertEqual(local.values, {})                              # nobody looks: nothing is read


class AlertsTest(SettingsCase):
    def test_once_until_it_was_fine(self):
        w = alerts.Watcher()
        self.assertEqual([w.update("cpu", v, 90, 2) for v in (95, 80, 95, 95, 96, 88, 95, 95, 84, 95, 95)],
                         [False, False, False, True, False, False, False, False, False, False, True])
        self.assertEqual([w.update("b", v, 15, below=True) for v in (50, 15, 14, 18, 15, 21, 15)],
                         [False, True, False, False, False, False, True])

    def test_check(self):
        said = []
        backend = Backend("http://127.0.0.1:9")
        local = localsystem.LocalSystem(sensors=test_edge.FakeSensors)
        local.cpu, local.gpu = 97.0, 40.0
        disks = [{"MountPoint": "/var/home", "Device": "a", "UsedPercent": 97, "AvailableData": True},
                 {"MountPoint": "/", "Device": "a", "UsedPercent": 97, "AvailableData": True}]
        batteries = {"m": {"Device": "Mouse", "Level": 9}, "k": {"Device": "Keys", "Level": 3, "Charging": True},
                     "o": {"Device": "Off", "Level": 0}}
        a = alerts.Alerts(self.settings, backend, local, notify=lambda t, b: said.append(b),
                          disks=lambda: disks, batteries=lambda: batteries)
        self.assertFalse(a.timer.isActive())                            # off until the user wants it
        self.settings.alerts = True
        self.assertTrue(a.timer.isActive())
        a.check()
        self.assertEqual(said, ["/: 97 %", "Mouse: 9 %"])
        a.check()
        a.check()
        self.assertEqual(said[2:], ["97 °C"])
        self.settings.alertDisk = 0
        self.settings.alerts = False
        self.assertFalse(a.timer.isActive())


if __name__ == "__main__":
    unittest.main()
