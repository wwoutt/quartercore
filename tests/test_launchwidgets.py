# Tests for the kiosk widgets 74-78 (quartercore/launchwidgets.py)
# Author: wwoutt (2026-12-23), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Run: python3 -m unittest discover -s tests
# Nothing is started or pressed: the programs and tools are looked up in fake folders.

import datetime
import sys
import tempfile
import unittest
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quartercore import launchwidgets as l  # noqa: E402
from quartercore import notewidgets as notes  # noqa: E402

AMS = ZoneInfo("Europe/Amsterdam")


class DateTest(unittest.TestCase):
    def test_week(self):
        view = l.date_view(datetime.datetime(2026, 12, 23, 9, 0))
        self.assertEqual((view["week"], view["weekday"], view["dayOfYear"], view["daysInYear"]), (52, 3, 357, 365))
        self.assertEqual(l.date_view(datetime.datetime(2027, 1, 1))["week"], 53)      # ISO: still 2026's week 53
        self.assertEqual(l.date_view(datetime.datetime(2027, 1, 1))["weekYear"], 2026)


class CountdownTest(unittest.TestCase):
    def test_days_and_birthdays(self):
        now = datetime.datetime(2026, 12, 23, 10, 0)
        view = l.countdown_view({"title": "Holiday", "date": "2027-02-14"}, now)
        self.assertEqual((view["title"], view["days"], view["past"], view["years"]), ("Holiday", 53, False, None))
        birthday = l.countdown_view({"date": "1990-03-05", "yearly": True}, now)
        self.assertEqual((birthday["days"], birthday["years"], birthday["date"]), (72, 37, "05-03-2027"))
        today = l.countdown_view({"date": "1990-12-23", "yearly": True}, now)
        self.assertEqual((today["today"], today["days"], today["years"]), (True, 0, 36))
        leap = l.countdown_view({"date": "2000-02-29", "yearly": True}, now)
        self.assertEqual(leap["date"], "28-02-2027")
        timed = l.countdown_view({"date": "2026-12-24", "time": "18:30"}, now)
        self.assertEqual((timed["hasTime"], timed["targetAt"]),
                         (True, datetime.datetime(2026, 12, 24, 18, 30).timestamp() * 1000))
        self.assertTrue(l.countdown_view({"date": "2026-12-01"}, now)["past"])
        self.assertEqual(l.countdown_view({"date": "soon"}, now)["reason"], "noDate")
        self.assertFalse(l.countdown_view({"date": "2027-01-01", "time": "25:00"}, now)["hasTime"])


class TimelineTest(unittest.TestCase):
    def test_lanes(self):
        def event(start, end, summary, whole=False):
            return {"start": start, "end": end, "allDay": whole, "summary": summary, "location": "", "rrule": None,
                    "exdates": set()}
        day = datetime.datetime(2026, 12, 23, tzinfo=AMS)
        events = [event(day.replace(hour=9), day.replace(hour=10), "A"),
                  event(day.replace(hour=9, minute=30), day.replace(hour=11), "B"),
                  event(day.replace(hour=10), day.replace(hour=10, minute=30), "C"),
                  event(day.replace(hour=6), day.replace(hour=7), "Early"),
                  event(day, day + datetime.timedelta(days=1), "Holiday", whole=True),
                  event(day + datetime.timedelta(days=1, hours=9), day + datetime.timedelta(days=1, hours=10), "Tomorrow")]
        view = l.timeline_view(events, day.replace(hour=9, minute=45), 8, 20)
        self.assertEqual(view["allDay"], ["Holiday"])
        self.assertEqual([(e["summary"], e["lane"]) for e in view["events"]], [("Early", 0), ("A", 0), ("B", 1), ("C", 0)])
        self.assertEqual((view["from"], view["to"], view["lanes"], view["now"]), (360, 1200, 2, 585))
        self.assertEqual(view["events"][1]["time"], "09:00–10:00")
        self.assertEqual(l.timeline_view(None, day, error="network")["reason"], "network")

    def test_from_ics(self):
        events = notes.parse_ics("BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART;TZID=Europe/Amsterdam:20261201T080000\n"
                                 "DTEND;TZID=Europe/Amsterdam:20261201T083000\nRRULE:FREQ=DAILY\nSUMMARY:Run\n"
                                 "END:VEVENT\nEND:VCALENDAR\n", local=AMS)
        view = l.timeline_view(events, datetime.datetime(2026, 12, 23, 12, tzinfo=AMS))
        self.assertEqual([(e["summary"], e["start"]) for e in view["events"]], [("Run", 480)])


class ShortcutTest(unittest.TestCase):
    def test_buttons(self):
        buttons = l.parse_buttons("Copy=keys:ctrl+c | Overview=kde:kwin/Overview|Shell=run:konsole -e 'htop'"
                                  " | Bad=keys:ctrl+nope | Site=open:https://example.org | nothing | X=fly:away")
        self.assertEqual([(b["label"], b["kind"]) for b in buttons],
                         [("Copy", "keys"), ("Overview", "kde"), ("Shell", "run"), ("Bad", "bad"), ("Site", "open")])
        self.assertEqual(l.split_command(buttons[2]["target"]), ["konsole", "-e", "htop"])
        self.assertIsNone(l.split_command("echo 'unclosed"))
        view = l.buttons_view(buttons, None)
        self.assertEqual([b["works"] for b in view["buttons"]], [False, True, True, False, True])

    def test_keys(self):
        self.assertEqual(l.key_codes("ctrl+shift+t"), [29, 42, 20])
        self.assertEqual(l.key_codes("super+1"), [125, 2])
        self.assertEqual(l.key_codes("ctrl+0"), [29, 11])
        self.assertIsNone(l.key_codes("ctrl+unknown"))
        self.assertEqual(l.key_command("ydotool", "ctrl+c"), ["ydotool", "key", "29:1", "46:1", "46:0", "29:0"])
        self.assertEqual(l.key_command("xdotool", "win+e"), ["xdotool", "key", "--clearmodifiers", "super+e"])
        with tempfile.TemporaryDirectory() as folder:
            socket = Path(folder) / ".ydotool_socket"
            socket.touch()
            env = {"XDG_RUNTIME_DIR": folder, "XDG_SESSION_TYPE": "wayland"}
            self.assertEqual(l.key_tool(env, which=lambda n: "/usr/bin/" + n), "ydotool")
            socket.unlink()
            self.assertIsNone(l.key_tool(env, which=lambda n: "/usr/bin/" + n))       # no daemon, no X11
            self.assertEqual(l.key_tool(dict(env, XDG_SESSION_TYPE="x11"), which=lambda n: "/usr/bin/" + n), "xdotool")


class LauncherTest(unittest.TestCase):
    def test_find_and_start(self):
        with tempfile.TemporaryDirectory() as folder:
            apps = Path(folder) / "applications"
            (apps / "kde").mkdir(parents=True)
            (apps / "org.kde.konsole.desktop").write_text(
                "[Desktop Entry]\nType=Application\nName=Konsole\nName[nl]=Konsole NL\nIcon=utilities-terminal\n"
                "Exec=konsole %U\n[Desktop Action new]\nExec=konsole --new\n")
            (apps / "org.mozilla.firefox.desktop").write_text(
                "[Desktop Entry]\nName=Firefox\nIcon=firefox\nExec=firefox --name %c %i %u 100%%\n")
            (apps / "kde" / "nested.desktop").write_text("[Desktop Entry]\nName=Nested\nExec=nested\n")
            (apps / "link.desktop").write_text("[Desktop Entry]\nType=Link\nName=Web\nURL=https://x\n")
            (apps / "top.desktop").write_text("[Desktop Entry]\nName=Top\nExec=htop\nTerminal=true\n")
            dirs = [apps]
            konsole = l.find_app("org.kde.konsole", dirs)
            self.assertEqual((konsole["name"], konsole["icon"]), ("Konsole", "utilities-terminal"))
            self.assertEqual(l.launch_words(konsole), ["konsole"])
            firefox = l.find_app("firefox", dirs)
            self.assertEqual(l.launch_words(firefox), ["firefox", "--name", "Firefox", "--icon", "firefox", "100%"])
            self.assertEqual(l.find_app("kde-nested", dirs)["name"], "Nested")
            self.assertIsNone(l.find_app("link", dirs))
            self.assertIsNone(l.find_app("nothing", dirs))
            top = l.find_app("top", dirs)
            words = l.launch_words(top)
            self.assertTrue(words is None or words[1:] == ["-e", "htop"])
        self.assertEqual(l.launcher_view([], ["x"])["missing"], ["x"])
        self.assertFalse(l.start_detached(None))


if __name__ == "__main__":
    unittest.main()
