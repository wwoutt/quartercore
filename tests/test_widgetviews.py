# Tests for the kiosk widgets 29-33 (quartercore/widgetviews.py)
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


if __name__ == "__main__":
    unittest.main()
