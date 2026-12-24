# Tests for desktopwidgets.py: window, desktop and audio readers with fake commands
# Author: wwoutt (2026-12-24), written by Claude (Anthropic)
# License: GPL-3.0 or later

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quartercore import desktopwidgets as d  # noqa: E402

SINKS = [{"name": "alsa_output.usb-headset", "description": "USB Headset", "mute": False,
          "volume": {"front-left": {"value_percent": "50%"}, "front-right": {"value_percent": "60%"}},
          "properties": {"device.bus": "usb", "device.form_factor": "headset"}},
         {"name": "alsa_output.pci-speakers", "description": "Speakers", "mute": True,
          "volume": {"mono": {"value_percent": "30%"}}, "properties": {}}]
SOURCES = [{"name": "alsa_input.mic", "description": "Mic", "mute": False,
            "volume": {"mono": {"value_percent": "70%"}}, "properties": {}},
           {"name": "alsa_output.pci-speakers.monitor", "description": "Monitor", "mute": False, "volume": {}}]
INPUTS = [{"index": 12, "sink": 1, "mute": False, "corked": True,
           "volume": {"front-left": {"value_percent": "100%"}},
           "properties": {"application.name": "Firefox", "application.icon_name": "firefox", "media.name": "Song"}}]


class FakeRun:
    def __init__(self, answers):
        self.answers, self.calls = answers, []

    def __call__(self, args, timeout=5):
        self.calls.append(args)
        for key, answer in self.answers.items():
            if " ".join(args).endswith(key):
                return answer
        return ""


class AudioTest(unittest.TestCase):
    def audio(self, present=True):
        run = FakeRun({"list sinks": json.dumps(SINKS), "list sources": json.dumps(SOURCES),
                       "list sink-inputs": json.dumps(INPUTS), "get-default-sink": "alsa_output.usb-headset\n",
                       "get-default-source": "alsa_input.mic\n"})
        return d.Audio(run=run, which=lambda name: "/usr/bin/pactl" if present else None), run

    def test_read_devices_and_streams(self):
        audio, run = self.audio()
        found = audio.read(inputs=True, streams=True)
        head, speakers = found["outputs"]
        self.assertEqual((head["volume"], head["default"], head["headset"]), (55, True, True))
        self.assertEqual((speakers["volume"], speakers["mute"], speakers["default"]), (30, True, False))
        self.assertEqual([i["name"] for i in found["inputs"]], ["alsa_input.mic"])     # monitors left out
        self.assertEqual(found["streams"][0], {"name": "12", "sink": 1, "app": "Firefox", "title": "Song",
                                               "icon": "firefox", "volume": 100, "mute": False, "corked": True})
        self.assertEqual(len(d.devices_view(found, True)["devices"]), 3)
        self.assertEqual(len(d.devices_view(found)["devices"]), 2)

    def test_without_pactl(self):
        audio, _ = self.audio(present=False)
        self.assertIsNone(audio.read())
        self.assertEqual(d.outputs_view(None), {"available": False})
        self.assertEqual(d.streams_view(None), {"available": False})

    def test_changes(self):
        audio, run = self.audio()
        self.assertTrue(audio.set_volume("output", "alsa_output.pci-speakers", 180))
        self.assertEqual(run.calls[-1], ["pactl", "set-sink-volume", "alsa_output.pci-speakers", "150%"])
        audio.set_volume("stream", "12", 40)
        self.assertEqual(run.calls[-1], ["pactl", "set-sink-input-volume", "12", "40%"])
        audio.toggle_mute("input", "alsa_input.mic")
        self.assertEqual(run.calls[-1], ["pactl", "set-source-mute", "alsa_input.mic", "toggle"])
        audio.set_default("alsa_output.usb-headset")
        self.assertEqual(run.calls[-1], ["pactl", "set-default-sink", "alsa_output.usb-headset"])
        count = len(run.calls)
        self.assertFalse(audio.set_volume("output", "x; rm -rf ~", 10))   # odd names never reach pactl
        self.assertFalse(audio.set_volume("bogus", "x", 10))
        self.assertFalse(audio.set_default("--help me"))
        self.assertEqual(len(run.calls), count)


class DesktopsTest(unittest.TestCase):
    def test_kwin(self):
        run = FakeRun({"desktops": json.dumps({"type": "a(uss)", "data": [[1, "b", "Two"], [0, "a", "One"]]}),
                       "current": json.dumps({"type": "s", "data": "b"})})
        desktops = d.Desktops(run=run, which=lambda name: "/usr/bin/" + name, env={})
        found = desktops.read()
        self.assertEqual(found["desktops"], [{"id": "a", "name": "One", "current": False},
                                             {"id": "b", "name": "Two", "current": True}])
        self.assertTrue(desktops.switch("a"))
        self.assertEqual(run.calls[-1][-3:], ["current", "s", "a"])
        self.assertFalse(desktops.switch("a b"))

    def test_wmctrl_and_nothing(self):
        text = "0  * DG: 1920x1080  VP: 0,0  WA: 0,0 1920x1040  Work\n1  - DG: 1920x1080  VP: N/A  WA: 0,0 1920x1040  Play\n"
        run = FakeRun({"-d": text})
        desktops = d.Desktops(run=run, which=lambda name: "/usr/bin/wmctrl" if name == "wmctrl" else None,
                              env={"XDG_SESSION_TYPE": "x11"})
        self.assertEqual(desktops.read()["desktops"], [{"id": "0", "name": "Work", "current": True},
                                                       {"id": "1", "name": "Play", "current": False}])
        self.assertTrue(desktops.switch("1"))
        self.assertEqual(run.calls[-1], ["wmctrl", "-s", "1"])
        none = d.Desktops(run=run, which=lambda name: None, env={})
        self.assertIsNone(none.read())
        self.assertEqual(d.desktops_view(None), {"available": False})


class WindowsTest(unittest.TestCase):
    def test_parse_wmctrl(self):
        text = ("0x01e00003 -1 plasmashell.plasmashell host Panel\n"
                "0x03400007  0 kate.kate host notes.txt — Kate\n"
                "0x03600001  1 firefox.Firefox host Start Page\n")
        rows = d.parse_wmctrl(text, "_NET_ACTIVE_WINDOW(WINDOW): window id # 0x3600001")
        self.assertEqual([(r["app"], r["title"], r["active"]) for r in rows],
                         [("kate", "notes.txt — Kate", False), ("Firefox", "Start Page", True)])

    def test_view_and_kwin_list(self):
        self.assertEqual(d.windows_view(None, None), {"available": False, "reason": "noWindowManager"})
        self.assertEqual(d.windows_view(None, "kwin"), {"available": False, "reason": "loading"})
        windows = d.Windows(connect=False)
        seen = []
        windows.changed.connect(lambda: seen.append(1))
        windows._got(json.dumps([{"id": "{1}", "title": "Quartercore", "app": "quartercore"},
                                 {"id": "{2}", "title": "", "app": "kate", "active": True}]))
        self.assertEqual(seen, [1])
        view = d.windows_view(windows.windows, "kwin")
        self.assertEqual([(w["id"], w["title"], w["active"]) for w in view["windows"]], [("{2}", "kate", True)])
        windows._got("not json")                      # a broken message is ignored
        self.assertEqual(len(windows.windows), 1)

    def test_activate_refuses_odd_ids(self):
        windows = d.Windows(connect=False)
        windows.kind = "kwin"
        self.assertFalse(windows.activate('"); workspace.x(); ("'))
        windows.kind = None
        self.assertFalse(windows.activate("{1}"))


if __name__ == "__main__":
    unittest.main()
