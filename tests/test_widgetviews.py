# Tests for the kiosk widgets 29-38 (quartercore/widgetviews.py)
# Author: wwoutt (2026-12-23), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Run: python3 -m unittest discover -s tests

import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import fake_openlinkhub  # noqa: E402
from quartercore import widgetviews as v  # noqa: E402


def devices():
    return {"HUB1": copy.deepcopy(fake_openlinkhub.HUB), "HS1": fake_openlinkhub.initial_headset(),
            "PSU1": copy.deepcopy(fake_openlinkhub.PSU)}


class BrightnessTest(unittest.TestCase):
    def test_devices_and_view(self):
        d = devices()
        d["HS1"]["DeviceProfile"]["BrightnessSlider"] = 50
        self.assertEqual(v.brightness_devices(d), {"HUB1": 100, "HS1": 50})
        self.assertEqual(v.brightness_view(d), {"available": True, "value": 75, "count": 2})
        self.assertEqual(v.brightness_view(d, chosen=20)["value"], 20)
        self.assertEqual(v.brightness_view({"PSU1": d["PSU1"]})["reason"], "noDevices")
        self.assertEqual(v.brightness_view(None)["reason"], "noOpenLinkHub")


class HeadsetTest(unittest.TestCase):
    def test_finds_the_headset(self):
        view = v.headset_widget_view(devices(), {})
        self.assertEqual((view["serial"], view["battery"], view["connected"], view["hasSidetone"]), ("HS1", 80, True, True))
        self.assertEqual([p["name"] for p in view["profiles"]], ["default", "music"])
        self.assertTrue(view["profiles"][0]["active"])
        self.assertEqual(v.headset_widget_view({"HUB1": devices()["HUB1"]}, {})["reason"], "noDevices")


class MicrophoneTest(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(v.parse_wpctl("Volume: 0.95\n"), (0.95, False))
        self.assertEqual(v.parse_wpctl("Volume: 0.40 [MUTED]\n"), (0.40, True))
        self.assertIsNone(v.parse_wpctl(""))

    def test_wpctl_and_toggle(self):
        calls = []
        state = {"muted": False}

        def run(args):
            calls.append(args)
            if args[1] == "set-mute":
                state["muted"] = not state["muted"]
                return ""
            return "Volume: 0.50" + (" [MUTED]" if state["muted"] else "")
        mic = v.Microphone(run=run, which=lambda name: "/usr/bin/" + name)
        self.assertEqual(v.microphone_view(mic.read()), {"available": True, "muted": False, "volume": "50 %"})
        mic.toggle()
        self.assertTrue(mic.read()[1])
        self.assertEqual(calls[1], ["wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", "toggle"])

    def test_pactl(self):
        answers = {"get-source-mute": "Mute: yes\n", "get-source-volume": "Volume: front-left: 39321 /  60% / -13 dB"}
        mic = v.Microphone(run=lambda args: answers[args[1]], which=lambda name: name == "pactl" and "/usr/bin/pactl")
        self.assertEqual(mic.read(), (0.6, True))

    def test_none(self):
        mic = v.Microphone(run=lambda args: "", which=lambda name: None)
        self.assertIsNone(mic.read())
        self.assertFalse(v.microphone_view(None)["available"])


class BatteryAlertTest(unittest.TestCase):
    def test_low_first_and_charging_ignored(self):
        rows = [{"name": "Mouse", "level": 15, "charging": False}, {"name": "Headset", "level": 5, "charging": False},
                {"name": "Pad", "level": 10, "charging": True}, {"name": "Keyboard", "level": 90, "charging": False}]
        view = v.battery_alert_view(rows, {"limit": 20})
        self.assertEqual([r["name"] for r in view["low"]], ["Headset", "Mouse"])
        self.assertEqual(view["count"], 4)
        self.assertEqual(v.battery_alert_view(rows, {"limit": 4})["low"], [])


class QuietTest(unittest.TestCase):
    def test_view(self):
        d = devices()
        self.assertEqual(v.speed_hubs(d), {"HUB1": ["Normal", "Normal"]})
        view = v.quiet_view(d, {})
        self.assertEqual((view["quiet"], view["current"], view["quietProfile"]), (False, "Normal", "Quiet"))
        for c in d["HUB1"]["devices"].values():
            if c.get("HasSpeed"):
                c["profile"] = "Quiet"
        self.assertTrue(v.quiet_view(d, {})["quiet"])
        self.assertEqual(v.quiet_view({"PSU1": d["PSU1"]}, {})["reason"], "noDevices")

    def test_fans_that_cannot_be_quiet_do_not_count(self):
        """Otherwise quiet mode never counts as on, and can't be turned off again."""
        board = fake_openlinkhub.initial_cooler("motherboard.html")
        board["devices"]["2"]["profile"] = "Quiet"              # fan 1 is left to the BIOS
        self.assertTrue(v.quiet_view({"MB1": board}, {})["quiet"])
        board["devices"]["2"]["headerMode"] = 2
        self.assertEqual(v.quiet_view({"MB1": board}, {})["reason"], "noDevices")


class FanGridAndSensorsTest(unittest.TestCase):
    def test_fan_grid(self):
        view = v.fan_grid_view(fake_openlinkhub.STATS_DEVICES, {"max": 2400})
        self.assertEqual([(f["name"], f["rpm"], f["fill"]) for f in view["fans"]],
                         [("iCUE LINK RX RGB", "700", 700 / 2400), ("iCUE LINK TITAN 360", "2400", 1.0)])
        self.assertEqual(v.fan_grid_view({}, {})["reason"], "noDevices")
        self.assertEqual(v.fan_grid_view(None, {})["reason"], "noOpenLinkHub")
        stopped = {"H": {"Devices": {"1": {"Device": "Fan", "Speed": "0 RPM"}}}}
        self.assertTrue(v.fan_grid_view(stopped, {})["fans"][0]["stopped"])

    def test_sensors(self):
        view = v.sensors_view(fake_openlinkhub.STATS_DEVICES, {"warnAt": 28})
        self.assertEqual([(r["name"], r["value"], r["warn"]) for r in view["sensors"]],
                         [("iCUE LINK TITAN 360", "26.5", False), ("Temperature probe", "30.0", True)])
        f = v.sensors_view(fake_openlinkhub.STATS_DEVICES, {"unit": "°F"}, lambda c, u: c * 9 / 5 + 32)
        self.assertEqual((f["unit"], f["sensors"][1]["value"]), ("°F", "86.0"))
        self.assertEqual(v.sensors_view({"X": {"Devices": {}}}, {})["reason"], "noDevices")


class FirmwareTest(unittest.TestCase):
    def test_versions(self):
        view = v.firmware_view(devices())
        names = [r["name"] for r in view["devices"]]
        self.assertEqual(names, sorted(names, key=str.lower))
        self.assertIn({"name": "HS80 MAX WIRELESS", "firmware": ""}, view["devices"])
        self.assertIn({"name": "iCUE LINK System Hub", "firmware": "1.0"}, view["devices"])
        self.assertEqual(v.firmware_view({})["reason"], "noDevices")


class CpuCoresTest(unittest.TestCase):
    def test_loads_per_core(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            stat = Path(folder) / "stat"
            stat.write_text("cpu 0 0 0 0 0 0 0\ncpu0 10 0 0 90 0 0 0\ncpu1 0 0 0 100 0 0 0\nintr 5\n")
            cores = v.CpuCores(str(stat))
            self.assertEqual(cores.read(), [])           # no difference yet
            stat.write_text("cpu 0 0 0 0 0 0 0\ncpu0 60 0 0 140 0 0 0\ncpu1 100 0 0 100 0 0 0\n")
            self.assertEqual(cores.read(), [50.0, 100.0])
            view = v.cores_view([50.0, 100.0])
            self.assertEqual((view["average"], view["cores"][1]["value"]), ("75 %", 100))
        self.assertIsNone(v.CpuCores("/does/not/exist").read())
        self.assertFalse(v.cores_view(None)["available"])

    def test_clocks(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            for cpu, khz in ((0, 3000000), (1, 4500000), (10, 800000)):
                path = Path(folder) / ("cpu%d" % cpu) / "cpufreq"
                path.mkdir(parents=True)
                (path / "scaling_cur_freq").write_text("%d\n" % khz)
            self.assertEqual(v.cpu_clocks(folder, "/nope"), [3000.0, 4500.0, 800.0])
            info = Path(folder) / "cpuinfo"
            info.write_text("processor : 0\ncpu MHz\t\t: 2100.5\nprocessor : 1\ncpu MHz\t\t: 3900.0\n")
            self.assertEqual(v.cpu_clocks(folder + "/empty", str(info)), [2100.5, 3900.0])
        self.assertIsNone(v.cpu_clocks("/nope", "/nope"))
        view = v.clocks_view([3000.0, 4500.0])
        self.assertEqual((view["average"], view["highest"], view["cores"][0]["value"]), ("3.75 GHz", "4.50 GHz", "3.0"))


if __name__ == "__main__":
    unittest.main()
