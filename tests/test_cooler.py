# Tests for the page of Commander hubs and coolers; the requests are recorded, nothing is sent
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

from fake_openlinkhub import initial_cooler, initial_profiles  # noqa: E402
from quartercore.backend import Backend, page_kind  # noqa: E402
from quartercore.cooler import TEMPLATES, Cooler, cooler_view, takes_profile  # noqa: E402

PROFILES = initial_profiles()


def view(template, **profile):
    return cooler_view(initial_cooler(template, **profile), PROFILES)


class CoolerViewTest(unittest.TestCase):
    def test_every_kind_has_the_page(self):
        for template in TEMPLATES:
            v = view(template)
            self.assertEqual(page_kind(initial_cooler(template)), "cooler")
            self.assertTrue(any(c["hasSpeed"] for c in v["channels"]), template)
            self.assertEqual((v["userProfile"], v["brightness"]), ("default", 90 if v["hasBrightness"] else 0))
            json.dumps(v)

    def test_a_pump_with_fixed_speeds(self):
        pump, fan = view("elite.html")["channels"]
        self.assertEqual((pump["speedChoices"], pump["fixedSpeeds"], pump["temperature"]),
                         (["Quiet", "Normal", "Performance"], True, "33.5 °C"))
        self.assertIn("Gaming", fan["speedChoices"])
        self.assertEqual(view("hydro.html")["channels"][0]["speedChoices"], ["Normal", "Quiet", "Performance"])
        # The PLATINUM pump follows a temperature profile
        self.assertFalse(view("platinum.html")["channels"][0]["fixedSpeeds"])

    def test_only_profiles_the_device_accepts(self):
        self.assertNotIn("Liquid", view("ccxt.html")["speedChoices"])         # no pump
        self.assertIn("Liquid", view("cc.html")["speedChoices"])
        self.assertNotIn("Liquid", view("platinum.html")["speedChoices"])     # no linear profiles
        device = initial_cooler("ccxt.html")
        device["devices"]["0"]["label"] = "Pump"                              # how OpenLinkHub knows it there
        extra = {"Mine": {"sensor": 4, "device": "CO1"}, "Other": {"sensor": 4, "device": "XX9"},
                 "Memory": {"sensor": 4, "device": "i2c-1"}, "Psu": {"sensor": 10}}
        choices = cooler_view(device, dict(PROFILES, **extra))["speedChoices"]
        self.assertEqual([n for n in ("Liquid", "Mine", "Other", "Memory", "Psu") if n in choices], ["Liquid", "Mine", "Memory"])
        self.assertNotIn("aioCriticalTemperature", choices)

    def test_lights(self):
        self.assertEqual([(i["channelId"], i["label"]) for i in view("ccxt.html")["lights"]], [(0, ""), (1, "Top")])
        self.assertEqual([i["name"] for i in view("elite.html")["lights"]], ["Pump"])     # the fans have none
        v = view("cpro.html")
        self.assertEqual(([i["channelId"] for i in v["lights"]], [c["channelId"] for c in v["channels"]]), ([10], [0, 6]))
        v = view("hydro.html")
        self.assertEqual((v["lights"], v["hasProfiles"], v["hasCluster"], v["hasOpenRgb"]), ([], False, False, False))
        self.assertEqual(view("ccxt.html")["lights"][0]["speed"], 2.0)        # 3 would be refused

    def test_ports_screen_and_rails(self):
        v = view("ccxt.html")
        self.assertEqual(v["hubs"], [{"port": 0, "type": 5, "amount": 3}])
        self.assertEqual([(p["port"], p["type"]) for p in v["ledPorts"]], [(2, 1), (3, 0)])
        v = view("cpro.html")
        self.assertEqual((len(v["hubs"]), v["ledTypes"][0], v["rails"][0]),
                         (2, {"value": 0, "name": "None"}, {"name": "12V", "volts": 12.08}))
        self.assertEqual((view("cc.html")["lcd"]["mode"], view("cduo.html")["lcd"]), (2, {}))
        device = initial_cooler("ccxt.html")
        device["IsCase"] = True
        self.assertEqual(cooler_view(device)["hubs"], [])

    def test_sparse_device_data(self):
        for template in TEMPLATES:
            v = cooler_view({"Template": template, "DeviceProfile": None, "devices": None})
            self.assertEqual((v["channels"], v["lights"], v["hubs"], v["lcd"]), ([], [], [], {}))


class FakeApi:
    def __init__(self):
        self.posts, self.fail_at, self.device = [], None, {}

    def post(self, path, body, done):
        self.posts.append((path, body))
        failed = self.fail_at == len(self.posts)
        done(not failed, {"message": "Refused"} if failed else {}, "")

    def get(self, path, done):
        done(True, {"device": self.device}, "")


class FakeBackend(QObject):
    activeChanged = Signal()
    notify = Signal(str, bool)

    def __init__(self, template):
        super().__init__()
        self.api, self.sent, self.told, self.reloads = FakeApi(), [], [], 0
        self.active = dict(view(template), page="cooler")
        self.notify.connect(lambda text, ok: self.told.append((text, ok)))

    def _load_active(self, serial):
        self.reloads += 1

    def _change(self, path, body, method="post"):
        assert body.pop("deviceId") == "CO1"
        self.sent.append((path, body))


class CoolerTest(unittest.TestCase):
    def setUp(self):
        self.qt = QCoreApplication.instance() or QCoreApplication([])

    def open(self, template):
        self.backend = FakeBackend(template)
        return Cooler(self.backend), self.backend.sent

    def test_speeds(self):
        cooler, sent = self.open("ccxt.html")
        cooler.setSpeed(1, "Quiet")
        cooler.setSpeed(6, "Quiet")             # a temperature probe
        cooler.setSpeed(1, "Liquid")            # there is no pump
        cooler.setAllSpeeds("Performance")
        self.assertEqual(sent, [("/api/speed", {"channelId": 1, "profile": "Quiet"}),
                                ("/api/speed", {"channelId": -1, "channelIds": [0, 1], "profile": "Performance"})])

    def test_a_pump_never_gets_an_unknown_speed(self):
        cooler, sent = self.open("elite.html")
        cooler.setSpeed(0, "Gaming")
        self.assertEqual(sent, [])
        cooler.setAllSpeeds("Gaming")
        self.assertEqual(self.backend.api.posts, [("/api/speed", {"deviceId": "CO1", "channelId": 1, "profile": "Gaming"})])
        cooler.setSpeed(0, "Performance")
        self.assertEqual(sent, [("/api/speed", {"channelId": 0, "profile": "Performance"})])

    def test_one_by_one_stops_at_a_failure(self):
        cooler, _ = self.open("platinum.html")
        self.backend.api.fail_at = 1
        cooler.setAllSpeeds("Quiet")
        self.assertEqual((len(self.backend.api.posts), self.backend.told, self.backend.reloads), (1, [("Refused", False)], 1))
        self.backend.api.fail_at = None
        cooler.setAllSpeeds("Quiet")
        self.assertEqual((len(self.backend.api.posts), len(self.backend.told), self.backend.told[-1][1]), (3, 2, True))

    def test_lights_and_labels(self):
        cooler, sent = self.open("ccxt.html")
        cooler.setLight(1, "rainbow")
        cooler.setLight(9, "rainbow")
        cooler.setAllLights("static")
        cooler.setLabel(1, 0, " Rear ")
        cooler.setLabel(1, 1, "Strip")
        cooler.setLabel(1, 1, " ")
        cooler.setCluster(True)
        cooler.setOpenRgb(False)
        self.assertEqual(sent, [
            ("/api/color", {"channelId": 1, "profile": "rainbow"}), ("/api/color", {"channelId": -1, "profile": "static"}),
            ("/api/label", {"channelId": 1, "deviceType": 0, "label": "Rear"}),
            ("/api/label", {"channelId": 1, "deviceType": 1, "label": "Strip"}),
            ("/api/color/setCluster", {"mode": 1}), ("/api/color/setOpenRgbIntegration", {"mode": 0})])

    def test_options_send_only_what_changed(self):
        cooler, sent = self.open("cduo.html")
        light = self.backend.active["lights"][0]
        cooler.setLightOptions(0, dict(light))
        self.assertEqual(sent, [])
        cooler.setLightOptions(0, dict(light, leds=90, ownLeds=True))
        self.assertEqual(sent.pop(), ("/api/color/override/update", {"channelId": 0, "enabled": True, "ledChannels": 50}))
        cooler.setLightOptions(0, dict(light, probe=6, minTemp=20, maxTemp=50))
        self.assertEqual(sent.pop(), ("/api/color/setTemperatureProbe", {
            "channelId": 0, "subDeviceId": 0, "probeChannelId": 6, "rgbMinTemp": 20.0, "rgbMaxTemp": 50.0}))
        cooler.setLightOptions(0, dict(light, probe=6, minTemp=50, maxTemp=50))
        self.assertEqual((sent, self.backend.told[-1][1]), ([], False))
        cooler.setLightOptions(0, dict(light, ownColors=True, start={"color": "#010203", "temperature": 300}, speed=9))
        path, body = sent.pop()
        self.assertEqual((path, body["enabled"], body["startColor"], body["speed"]), (
            "/api/color/setOverride", True, {"red": 1, "green": 2, "blue": 3, "temperature": 105}, 2.0))
        self.assertEqual(sent, [])

    def test_ports_and_screen(self):
        cooler, sent = self.open("cc.html")
        cooler.setLcd("brightness", 64)
        cooler.setLcd("image", 1)
        cooler.setHubType(1, 5)
        cooler.setHubAmount(1, 3)
        cooler.setLedPort(2, 0)
        self.assertEqual(sent, [
            ("/api/lcd/brightness", {"channelId": 0, "brightness": 64}), ("/api/hub/type", {"portId": 1, "deviceType": 5}),
            ("/api/hub/amount", {"portId": 1, "deviceAmount": 3}), ("/api/argb", {"portId": 2, "deviceType": 0})])

    def test_gpu_source_looks_at_the_result(self):
        """OpenLinkHub answers "failed" here, also when it worked."""
        cooler, _ = self.open("cone.html")
        self.backend.api.fail_at = 1
        self.backend.api.device = initial_cooler("cone.html", UseGpuTemperature=True)
        cooler.setGpuSource(True)
        self.assertTrue(self.backend.told[-1][1])
        cooler.setGpuSource(False)
        self.assertFalse(self.backend.told[-1][1])

    def test_motherboard_headers(self):
        """The server refuses a profile for a header in BIOS mode."""
        cooler, sent = self.open("motherboard.html")
        fan, pump = self.backend.active["channels"]
        self.assertEqual((fan["byBios"], pump["byBios"], fan["headerModes"][1]), (True, False, {"value": 2, "name": "BIOS"}))
        self.assertNotIn("Liquid", pump["speedChoices"])       # no liquid sensor, whatever the label says
        self.assertFalse(takes_profile({"headerMode": 5, "operatingModes": {"1": "PWM", "5": "Q-FAN"}}, "Quiet"))
        cooler.setSpeed(1, "Quiet")
        cooler.setHeaderMode(1, 7)
        self.assertEqual(sent, [])
        cooler.setHeaderMode(1, 1)
        cooler.setAllSpeeds("Quiet")
        self.assertEqual(sent, [("/api/operatingMode", {"channelId": 1, "operatingMode": 1}),
                                ("/api/speed", {"channelId": -1, "channelIds": [2], "profile": "Quiet"})])

    def test_nothing_when_another_page_is_open(self):
        cooler, sent = self.open("ccxt.html")
        self.backend.active = {"serial": "KB1", "page": "keyboard"}
        cooler.setSpeed(1, "Quiet")
        cooler.setAllSpeeds("Quiet")
        cooler.setAllLights("static")
        cooler.setGpuSource(True)
        cooler.setLcd("mode", 1)
        self.assertEqual((sent, self.backend.api.posts), ([], []))


class HubProfileTest(unittest.TestCase):
    """The tray menu, quiet mode and game mode use this for every fan at once."""
    def test_skips_a_pump_that_does_not_know_the_profile(self):
        self.qt = QCoreApplication.instance() or QCoreApplication([])
        backend = Backend("http://127.0.0.1:1")
        backend.api = FakeApi()
        backend.api.device = initial_cooler("elite.html")
        backend.setHubSpeedProfile("CO1", "Gaming")
        self.assertEqual([b["channelId"] for _, b in backend.api.posts], [1])
        backend.setHubSpeedProfile("CO1", "Quiet")
        self.assertEqual([b["channelId"] for _, b in backend.api.posts], [1, 0, 1])
        self.assertTrue(takes_profile({"PumpModes": {}}, "Gaming"))

    def test_leaves_the_fans_of_the_motherboard_alone(self):
        self.qt = QCoreApplication.instance() or QCoreApplication([])
        backend, told = Backend("http://127.0.0.1:1"), []
        backend.notify.connect(lambda text, ok: told.append(ok))
        backend.api = FakeApi()
        backend.api.device = device = initial_cooler("motherboard.html")
        backend.setHubSpeedProfile("CO1", "Quiet")
        self.assertEqual([b["channelId"] for _, b in backend.api.posts], [2])
        device["devices"]["2"]["headerMode"] = 2
        backend.setHubSpeedProfile("CO1", "Quiet")
        self.assertEqual((len(backend.api.posts), told[-1]), (1, False))


class CoolerPageTest(unittest.TestCase):
    def test_the_page(self):
        """Every kind draws without warnings; with the mouse and keyboard: a speed and the light options."""
        out = subprocess.run([sys.executable, str(HERE / "cooler_check.py")], capture_output=True, text=True, timeout=60)
        lines = [line for line in out.stdout.splitlines() if line.startswith("{")]
        self.assertTrue(lines, out.stderr[-2000:])
        result = json.loads(lines[-1])
        self.assertEqual(result["warnings"], [])
        self.assertEqual(result["drawn"], len(TEMPLATES))
        self.assertTrue(result["menuStaysOpen"])
        self.assertEqual(result["sent"], [
            ["/api/speed", {"deviceId": "CO1", "channelId": 1, "profile": "Performance"}],
            ["/api/color/override/update", {"deviceId": "CO1", "channelId": 1, "enabled": True, "ledChannels": 1}]])


if __name__ == "__main__":
    unittest.main()
