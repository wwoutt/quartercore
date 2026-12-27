# Tests for the mouse page; the requests are recorded, nothing is sent
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QCoreApplication, QObject, Signal  # noqa: E402

from fake_openlinkhub import initial_mouse  # noqa: E402
from quartercore.backend import page_kind  # noqa: E402
from quartercore.devicepage import global_profiles  # noqa: E402
from quartercore.mouse import TEMPLATES, Mouse, mouse_view  # noqa: E402


def keys(items):
    return [i["key"] for i in items]


class MouseViewTest(unittest.TestCase):
    def test_every_mouse_gets_the_page(self):
        self.assertEqual(len(TEMPLATES), 39)
        for template in TEMPLATES:
            for usb in (False, True):
                device = initial_mouse(template, usb)
                self.assertEqual(page_kind(device), "mouse")
                self.assertEqual(len(mouse_view(device)["stages"]), 5, template)

    def test_sparse_device_data(self):
        for template in TEMPLATES:
            v = mouse_view({"Template": template, "DeviceProfile": None, "KeyAssignment": None})
            self.assertEqual((v["stages"], v["buttons"], v["hasBattery"], v["connected"]), ([], [], False, True))

    def test_polling_rate_on_the_cable_sleep_without(self):
        self.assertEqual(keys(mouse_view(initial_mouse("m75W.html"))["choices"]), ["sleep", "lift"])
        self.assertEqual(keys(mouse_view(initial_mouse("m75W.html", True))["choices"]), ["polling", "lift"])
        self.assertEqual(keys(mouse_view(initial_mouse("sabrev2proW.html", True))["choices"]), ["polling", "sleep", "lift"])

    def test_each_mouse_shows_what_it_has(self):
        v = mouse_view(initial_mouse("sabrev2proW.html"))
        self.assertEqual((v["hasLighting"], v["hasBrightness"], v["zones"], v["stages"][0]["color"]), (False, False, [], ""))
        self.assertEqual(keys(v["switches"]), ["angle", "ripple", "motion"])
        v = mouse_view(initial_mouse("darkcorergbseW.html"))
        self.assertEqual([z["id"] for z in v["zones"]], ["0", "1", "dpi", "sniper"])
        self.assertEqual(keys(v["switches"]), ["angle"])
        v = mouse_view(initial_mouse("m65rgbultra.html"))
        self.assertEqual((len(v["tilts"]), v["stages"][1]["color"]), (4, "#ffa500"))
        self.assertEqual(keys(v["switches"]), ["angle", "response", "cluster", "openrgb"])
        v = mouse_view(dict(initial_mouse("glaivergb.html"), ButtonOptimizations={"1": "Extreme", "4": "Normal"}))
        self.assertIn("buttonResponse", keys(v["choices"]))

    def test_the_click_cannot_be_reassigned(self):
        self.assertEqual([b["keyId"] for b in mouse_view(initial_mouse())["buttons"]], [2, 4, 8])
        left = mouse_view(initial_mouse("m75W.html", LeftHandMode=1))
        self.assertEqual([b["keyId"] for b in left["buttons"]], [1, 4, 8])
        self.assertEqual(left["buttons"][-1]["value"], "game1")     # a global profile has a text


class FakeApi:
    def __init__(self):
        self.asked = []

    def get(self, path, done):
        self.asked.append(path)
        if path == "/api/application/manualProfiles":
            done(True, {"data": {"game1": {"applicationName": "Game one"}}}, None)


class FakeBackend(QObject):
    activeChanged = Signal()
    notify = Signal(str, bool)

    def __init__(self, template):
        super().__init__()
        self.api = FakeApi()
        self.sent = []
        self.active = dict(mouse_view(initial_mouse(template)), page="mouse")

    def _change(self, path, body, method="post"):
        self.sent.append((path, {k: v for k, v in body.items() if k != "deviceId"}))
        assert body["deviceId"] == "MS1"


class MouseTest(unittest.TestCase):
    def make(self, template="m75W.html"):
        self.qt = QCoreApplication.instance() or QCoreApplication([])
        self.backend = FakeBackend(template)
        mouse = Mouse(self.backend)
        self.backend.activeChanged.emit()
        return mouse

    def test_dpi(self):
        mouse = self.make()
        mouse.setStages({"1": 99999, "9": 500}, {})
        self.assertEqual(self.backend.sent, [("/api/mouse/dpi", {
            "stages": {"0": 400, "1": 26000, "2": 1200, "3": 1600, "4": 3200}})])
        self.backend.sent.clear()
        mouse.setStages({}, {"0": "#0000ff"})
        (path, body), = self.backend.sent
        self.assertEqual((path, len(body["colorZones"])), ("/api/mouse/dpiColors", 5))
        self.assertEqual(body["colorZones"]["0"], {"red": 0, "green": 0, "blue": 255})

    def test_zone_colors(self):
        self.make().setZoneColors({"0": "#010203"})
        (path, body), = self.backend.sent
        self.assertEqual((path, set(body), body["colorZones"]["0"]["blue"]), ("/api/mouse/zoneColors", {"colorZones"}, 3))
        self.make("nightswordrgb.html").setZoneColors({"dpi": "#010203"})
        body = self.backend.sent[0][1]
        self.assertEqual((set(body["colorZones"]), body["colorDpi"]["red"], body["isSniper"]), ({"0", "1"}, 1, True))
        self.assertEqual(body["colorSniper"], {"red": 255, "green": 0, "blue": 255})

    def test_settings(self):
        mouse = self.make()
        mouse.setSwitch("angle", True)
        mouse.setSwitch("cluster", False)
        mouse.setSwitch("unknown", True)
        mouse.setChoice("lift", 3)
        mouse.setChoice("sleep", 60)
        mouse.setChoice("unknown", 1)
        self.assertEqual(self.backend.sent, [
            ("/api/mouse/angleSnapping", {"angleSnapping": 1}), ("/api/color/setCluster", {"mode": 0}),
            ("/api/mouse/liftHeight", {"liftHeight": 3}), ("/api/mouse/sleep", {"sleepMode": 60})])

    def test_gestures(self):
        self.make("darkstarW.html").setGestures(True, {"2": 95})
        self.assertEqual(self.backend.sent, [("/api/mouse/gestures", {
            "multiGestures": 1, "zoneTilts": {"0": 20, "1": 20, "2": 80, "3": 20}})])

    def test_no_global_profiles_in_an_old_openlinkhub(self):
        self.assertEqual(global_profiles("not found"), [])
        self.assertEqual(global_profiles(None), [])

    def test_buttons(self):
        mouse = self.make()
        self.assertEqual(mouse.buttonValues["23"], [{"value": "game1", "name": "Game one"}])
        mouse.setButton(8, {"type": 23, "value": "game1"})
        mouse.setButton(4, {"type": 9, "value": 3})
        self.assertEqual([p for p, _ in self.backend.sent], ["/api/mouse/updateKeyAssignment"] * 2)
        self.assertEqual(self.backend.sent[0][1]["keyAssignmentValueString"], "game1")
        self.assertNotIn("keyAssignmentValue", self.backend.sent[0][1])
        self.assertEqual(self.backend.sent[1][1]["keyAssignmentValue"], 3)


if __name__ == "__main__":
    unittest.main()
