# Tests for the kiosk widgets 64-68 (quartercore/deskwidgets.py)
# Author: wwoutt (2026-12-23), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Run: python3 -m unittest discover -s tests
# Nothing goes online and nothing in /sys is touched: fake fetchers and fake sysfs trees.

import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quartercore import deskwidgets as d  # noqa: E402


class Clock:
    def __init__(self, now=1000.0):
        self.now = now

    def __call__(self):
        return self.now


class WishlistTest(unittest.TestCase):
    def test_deals(self):
        asked = []

        def fetch(url):
            asked.append(url)
            if "GetWishlist" in url:
                return {"response": {"items": [{"appid": 1}, {"appid": 2}, {"appid": 3}]}}
            query = json.loads(urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["input_json"][0])
            self.assertEqual(query["context"]["country_code"], "NL")
            return {"response": {"store_items": [
                {"appid": 1, "name": "Cheap", "best_purchase_option": {
                    "discount_pct": 75, "formatted_final_price": "2,49€", "formatted_original_price": "9,99€",
                    "active_discounts": [{"discount_end_date": 5000}]}},
                {"appid": 2, "name": "Full", "best_purchase_option": {"formatted_final_price": "19,99€"}},
                {"appid": 3, "name": "Gone"}]}}
        found = d.Wishlist(fetch).read("765", "NL")
        view = d.wishlist_view(found, 1, clock=lambda: 1000)
        self.assertEqual([(g["name"], g["discount"], g["price"], g["was"]) for g in view["deals"]],
                         [("Cheap", 75, "2,49€", "9,99€")])
        self.assertEqual(view["count"], 3)
        self.assertTrue(view["deals"][0]["until"])
        self.assertEqual(d.wishlist_view(found, 80)["deals"], [])

    def test_errors(self):
        def private(url):
            raise urllib.error.HTTPError(url, 403, "x", {}, io.BytesIO())
        self.assertEqual(d.wishlist_view(d.Wishlist(private).read("1", "NL"))["reason"], "private")
        self.assertEqual(d.Wishlist().read("", "NL")["error"], "noId")


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


class ControllerTest(unittest.TestCase):
    def test_pads_and_batteries(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            hid = root / "devices" / "hid" / "0005:054C:0CE6.0004"
            # A DualSense over Bluetooth with its battery, and a keyboard that also has a js node
            pad = hid / "input" / "input20"
            write(pad / "name", "DualSense Wireless Controller")
            write(pad / "id" / "bustype", "0005")
            write(pad / "uniq", "aa:bb")
            write(pad / "capabilities" / "key", "7fdb000000000000 0 0 0 0")
            keyboard = root / "devices" / "usb" / "input" / "input5"
            write(keyboard / "name", "Keyboard")
            write(keyboard / "capabilities" / "key", "ffff 0")
            supply = root / "power_supply" / "ps-controller-battery-aa:bb"
            for name, value in (("scope", "Device"), ("type", "Battery"), ("capacity", "62"), ("status", "Discharging")):
                write(supply / name, value)
            (supply / "device").symlink_to(hid)
            inputs = root / "input"
            inputs.mkdir()
            for js, target in (("js0", pad), ("js1", keyboard)):
                (inputs / js).mkdir()
                (inputs / js / "device").symlink_to(target)
            pads = d.controllers(inputs, root / "power_supply")
            self.assertEqual(pads, [{"name": "DualSense Wireless Controller", "connection": "bluetooth",
                                     "level": 62, "charging": False}])

    def test_has_key(self):
        self.assertTrue(d.has_key("7fdb000000000000 0 0 0 0", 0x130))
        self.assertFalse(d.has_key("ffff 0", 0x130))
        self.assertFalse(d.has_key("", 0x130))


class TasksTest(unittest.TestCase):
    def test_local_list(self):
        with tempfile.TemporaryDirectory() as folder:
            tasks = d.LocalTasks(Path(folder) / "tasks.json")
            tasks.add("  Buy   milk ")
            tasks.add("Call Ann")
            tasks.add("   ")
            first, second = tasks.items()
            self.assertEqual(first["summary"], "Buy milk")
            tasks.toggle(first["uid"])
            view = d.tasks_view(tasks.items(), "local")
            self.assertEqual([(t["summary"], t["done"]) for t in view["tasks"]], [("Call Ann", False), ("Buy milk", True)])
            self.assertEqual(view["open"], 1)
            tasks.clear_done()
            tasks.remove(second["uid"])
            self.assertEqual(tasks.items(), [])
        self.assertEqual(d.tasks_view(None, "todo.x", "noHa")["reason"], "noHa")
        self.assertEqual(d.tasks_view(None, "todo.x")["reason"], "loading")


class PomodoroTest(unittest.TestCase):
    def test_periods(self):
        clock = Clock()
        settings = {"workMinutes": 25, "breakMinutes": 5, "longBreakMinutes": 15, "rounds": 2, "autoStart": True}
        p = d.Pomodoro(clock)
        self.assertEqual(p.view(settings)["left"], 1500)
        p.toggle(settings)
        clock.now += 600
        p.toggle(settings)                          # pause with 15 minutes left
        clock.now += 9999
        self.assertEqual((p.view(settings)["left"], p.tick(settings)), (900, None))
        p.toggle(settings)
        clock.now += 900
        self.assertEqual(p.tick(settings), "work")
        self.assertEqual((p.phase, p.view(settings)["left"]), ("short", 300))
        clock.now += 300
        self.assertEqual(p.tick(settings), "short")
        self.assertEqual((p.phase, p.round), ("work", 2))
        p.skip(settings)
        self.assertEqual(p.phase, "long")           # round 2 of 2
        p.skip(settings)
        self.assertEqual((p.phase, p.round), ("work", 1))
        settings["autoStart"] = False
        clock.now += 1500
        self.assertEqual(p.tick(settings), "work")
        self.assertFalse(p.running)
        p.reset()
        self.assertEqual((p.phase, p.running, p.round), ("work", False, 1))


class ClocksTest(unittest.TestCase):
    def test_stopwatch_and_timers(self):
        clock = Clock()
        c = d.Clocks(clock)
        c.toggle_stopwatch()
        clock.now += 10
        c.lap()
        clock.now += 5
        c.toggle_stopwatch()
        view = c.view([1, 5])
        self.assertEqual((view["running"], view["elapsed"], view["laps"]), (False, 15000, [10000]))
        c.reset_stopwatch()
        self.assertEqual(c.view([])["elapsed"], 0)
        c.add_timer(1)
        c.add_timer(5)
        c.add_timer(0)
        clock.now += 61
        done = c.tick()
        self.assertEqual([t["minutes"] for t in done], [1])
        self.assertEqual(c.tick(), [])               # rings once
        self.assertEqual([t["ringing"] for t in c.view([])["timers"]], [True, False])
        c.remove_timer(done[0]["id"])
        self.assertEqual(len(c.timers), 1)

    def test_minute_list(self):
        self.assertEqual(d.minute_list("1, 5;10, x, 5, 0, 1.5"), [1, 5, 10, 1.5])
        self.assertEqual(d.minute_list(""), [])


if __name__ == "__main__":
    unittest.main()
