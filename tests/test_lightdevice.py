# Tests for the page of lighting nodes, mats, stands and screens; the requests are recorded, nothing is sent
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QCoreApplication, QObject, Signal  # noqa: E402

from fake_openlinkhub import initial_light  # noqa: E402
from quartercore.backend import page_kind  # noqa: E402
from quartercore.lightdevice import KINDS, TEMPLATES, LightDevice, light_device_view  # noqa: E402


def view(template, **profile):
    return light_device_view(initial_light(template, **profile))


class LightDeviceViewTest(unittest.TestCase):
    def test_every_kind_has_the_page(self):
        for template in TEMPLATES:
            v = view(template)
            self.assertEqual(page_kind(initial_light(template)), "light")
            self.assertEqual(v["brightness"], 80 if v["hasBrightness"] else 0)
            json.dumps(v)

    def test_lights_and_ports(self):
        v = view("lnpro.html")
        self.assertEqual([(c["channelId"], c["label"], c["canLabel"]) for c in v["lights"]], [(0, "", True), (1, "Top", True)])
        self.assertEqual([(h["port"], h["type"], h["amount"]) for h in v["hubs"]], [(0, 5, 2), (1, 0, 0)])
        self.assertEqual(len(view("lncore.html")["hubs"]), 1)
        self.assertEqual((view("st100.html")["lights"], view("lt100.html")["hubs"]), ([], []))

    def test_zones_lie_next_to_each_other(self):
        for template, count in (("st100.html", 9), ("mm700.html", 3), ("mm800.html", 15)):
            zones = view(template)["zones"]
            self.assertEqual([z["id"] for z in zones], list(range(1, count + 1)))
            size = KINDS[template]["zones"]["size"]
            cells = set()
            for z in zones:
                for x in range(round(z["width"] * size[0])):
                    for y in range(round(z["height"] * size[1])):
                        cell = (round(z["x"] * size[0]) + x, round(z["y"] * size[1]) + y)
                        self.assertNotIn(cell, cells, template)
                        self.assertTrue(cell[0] < size[0] and cell[1] < size[1], template)
                        cells.add(cell)
        self.assertEqual((view("mm700.html")["zones"][1]["name"], view("mm800.html")["zones"][0]["name"]), ("Logo", ""))
        self.assertEqual(view("mm700.html")["zones"][0]["color"], "#00ffff")

    def test_hardware_light(self):
        v = view("lt100.html")
        self.assertEqual([(h["value"], h["colors"]) for h in v["hardwareLights"]], [(1, 2), (5, 0), (7, 1)])
        self.assertEqual((v["hardwareLight"], v["hardwareOptions"]), (1, True))
        v = view("lncore.html", HardwareMode=4)
        self.assertEqual((v["hardwareLight"], v["hardwareOptions"], len(v["hardwareLights"])), (4, False, 3))

    def test_memory(self):
        v = view("memory.html")
        self.assertEqual((v["product"], [m["hasLight"] for m in v["lights"]]), ("VENGEANCE RGB DDR5", [True, False]))
        self.assertEqual(v["lights"][0]["detail"], "DDR5 · CMH32GX5M2B6000C30 · 41.0 °C")
        self.assertEqual([m["hasColors"] for m in v["lights"]], [True, False])
        fan = view("lnpro.html")["lights"][0]
        self.assertEqual((fan["hasLight"], fan["detail"]), (True, ""))

    def test_screens(self):
        self.assertEqual((view("xc7.html")["lcd"]["mode"], view("xc7.html")["lcd"]["levels"]), (2, []))
        self.assertEqual(view("nautilusLcd.html")["lcd"]["brightness"], 100)
        v = view("nexus.html")
        self.assertEqual(([s["value"] for s in v["screens"]], v["screen"], v["lcd"]), (["cpu-info", "time-info"], "cpu-info", {}))
        v = view("nexus.html", LCDMode="ABC;0")                 # the temperature of a cooler
        self.assertEqual((v["screens"][-1]["value"], v["screen"]), ("ABC;0", "ABC;0"))

    def test_sparse_device_data(self):
        for template in TEMPLATES:
            v = light_device_view({"Template": template, "DeviceProfile": None, "devices": None})
            self.assertEqual((v["lights"], v["zones"], v["hubs"], v["lcd"], v["screens"], v["hardwareLights"]),
                             ([], [], [], {}, [], []))


class FakeApi:
    def __init__(self):
        self.posts, self.fail_at = [], None

    def post(self, path, body, done):
        self.posts.append((path, body))
        failed = self.fail_at == len(self.posts)
        done(not failed, {"message": "Refused"} if failed else {}, "")


class FakeBackend(QObject):
    activeChanged = Signal()
    notify = Signal(str, bool)

    def __init__(self, template, **profile):
        super().__init__()
        self.api, self.sent, self.told = FakeApi(), [], []
        self.active = dict(view(template, **profile), page="light")
        self.notify.connect(lambda text, ok: self.told.append((text, ok)))

    def _load_active(self, serial):
        pass

    def _change(self, path, body, method="post"):
        assert body.pop("deviceId") == "LI1"
        self.sent.append((path, body))


class LightDeviceTest(unittest.TestCase):
    def setUp(self):
        self.qt = QCoreApplication.instance() or QCoreApplication([])

    def open(self, template, **profile):
        self.backend = FakeBackend(template, **profile)
        return LightDevice(self.backend), self.backend.sent

    def test_zone_colour_is_saved_and_shown(self):
        device, _ = self.open("mm700.html")
        device.setZone(2, "#ff8000")
        color = {"red": 255, "green": 128, "blue": 0}
        self.assertEqual(self.backend.api.posts, [
            ("/api/misc/color", {"deviceId": "LI1", "areaId": 2, "areaOption": 0, "color": color}),
            ("/api/keyboard/profile/save", {"deviceId": "LI1", "keyboardProfileName": "0", "new": False}),
            ("/api/color", {"deviceId": "LI1", "channelId": 0, "profile": "mousepad"})])
        self.assertEqual(self.backend.told, [("Colour set", True)])

    def test_all_zones_with_the_right_effect(self):
        device, _ = self.open("st100.html", RGBProfile="stand")
        device.setZone(0, "#ff8000")
        self.assertEqual([p for p, _ in self.backend.api.posts], ["/api/misc/color", "/api/keyboard/profile/save"])
        self.assertEqual((self.backend.api.posts[0][1]["areaId"], self.backend.api.posts[0][1]["areaOption"]), (1, 2))
        device.setZone(12, "#ff8000")
        device.setZone(1, "red?")
        self.assertEqual(len(self.backend.api.posts), 2)

    def test_a_refused_colour_changes_nothing_else(self):
        device, _ = self.open("mm800.html")
        self.backend.api.fail_at = 1
        device.setZone(3, "#ff8000")
        self.assertEqual((len(self.backend.api.posts), self.backend.told), (1, [("Refused", False)]))

    def test_hardware_light(self):
        device, sent = self.open("lnpro.html")
        device.setHardwareLight(0)              # already so: OpenLinkHub would call it an error
        device.setHardwareLight(99)
        device.setHardwareOptions(4, {"speed": 2})
        device.setHardwareLight(4)
        self.assertEqual(sent, [("/api/color/hardware", {"hardwareLight": 4})])
        device, sent = self.open("lt100.html")
        device.setHardwareLight(7)
        device.setHardwareOptions(7, {"start": "#010203", "speed": 2, "direction": 1})
        self.assertEqual(sent, [
            ("/api/devices/setHardwareLight", {"hardwareLight": 7}),
            ("/api/devices/setHardwareLights", {
                "keyId": 7, "startColor": {"red": 1, "green": 2, "blue": 3}, "endColor": {"red": 255, "green": 0, "blue": 0},
                "alternateColors": False, "direction": 1, "speed": 2})])

    def test_shared_with_the_coolers(self):
        device, sent = self.open("lnpro.html")
        device.setLight(1, "rainbow")
        device.setAllLights("static")
        device.setLabel(1, 0, "Rear")
        device.setHubType(1, 5)
        device.setBrightness(40)
        self.assertEqual(sent, [
            ("/api/color", {"channelId": 1, "profile": "rainbow"}), ("/api/color", {"channelId": -1, "profile": "static"}),
            ("/api/label", {"channelId": 1, "deviceType": 0, "label": "Rear"}),
            ("/api/hub/type", {"portId": 1, "deviceType": 5}), ("/api/brightness/gradual", {"brightness": 40})])

    def test_screens(self):
        device, sent = self.open("nautilusLcd.html")
        device.setLcd("mode", 9)
        device.setScreen("time-info")
        self.assertEqual(sent, [("/api/lcd", {"channelId": 0, "mode": 9})])
        device, sent = self.open("nexus.html")
        device.setLcd("mode", 9)
        device.setScreen("cpu-info")
        device.setScreen("time-info")
        self.assertEqual(sent, [("/api/lcd/profile", {"profile": "time-info"})])

    def test_own_colours_of_a_memory_module(self):
        device, sent = self.open("memory.html")
        device.setLightOptions(0, {"ownColors": True})
        self.assertEqual((sent[0][0], sent[0][1]["channelId"], sent[0][1]["enabled"], len(sent)),
                         ("/api/color/setOverride", 0, True, 1))

    def test_equalizer(self):
        device, sent = self.open("st100.html")
        device.setEqualizer({"3": 20})
        self.assertEqual((sent[0][0], len(sent[0][1]["equalizers"]), sent[0][1]["equalizers"]["3"]), ("/api/headset/equalizer", 10, 12))
        device, sent = self.open("mm700.html")
        device.setEqualizer({"3": 2})
        self.assertEqual(sent, [])

    def test_nothing_when_another_page_is_open(self):
        device, sent = self.open("lt100.html")
        self.backend.active = {"serial": "KB1", "page": "keyboard"}
        device.setZone(1, "#ff8000")
        device.setAllLights("static")
        device.setHardwareLight(5)
        device.setHardwareOptions(5, {})
        device.setScreen("time-info")
        device.setEqualizer({"1": 1})
        self.assertEqual((sent, self.backend.api.posts), ([], []))


class LightDevicePageTest(unittest.TestCase):
    def test_the_page(self):
        """Every kind draws without warnings; with the mouse: a zone, the device's own light and an equalizer band."""
        out = subprocess.run([sys.executable, str(HERE / "lightdevice_check.py")], capture_output=True, text=True, timeout=60)
        lines = [line for line in out.stdout.splitlines() if line.startswith("{")]
        self.assertTrue(lines, out.stderr[-2000:])
        result = json.loads(lines[-1])
        self.assertEqual(result["warnings"], [])
        self.assertEqual(result["drawn"], list(TEMPLATES))
        self.assertTrue(result["pickerStaysOpen"])
        self.assertEqual([p for p, _ in result["posts"]], ["/api/misc/color", "/api/keyboard/profile/save", "/api/color"])
        self.assertEqual(result["posts"][0][1]["areaId"], 13)
        self.assertEqual([p for p, _ in result["sent"]], ["/api/devices/setHardwareLights", "/api/headset/equalizer"])
        self.assertTrue(result["sent"][0][1]["alternateColors"])
        self.assertEqual(set(result["sent"][1][1]["equalizers"].values()) - {0}, {12})


if __name__ == "__main__":
    unittest.main()
