# Tests for the kiosk widgets 69-73 (quartercore/notewidgets.py)
# Author: wwoutt (2026-12-23), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Run: python3 -m unittest discover -s tests
# Nothing goes online: the calendar and the mail server are fakes.

import datetime
import imaplib
import sys
import tempfile
import time
import unittest
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quartercore import notewidgets as n  # noqa: E402

AMS = ZoneInfo("Europe/Amsterdam")

ICS = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:dentist
DTSTART;TZID=Europe/Amsterdam:20261228T091500
DTEND;TZID=Europe/Amsterdam:20261228T100000
SUMMARY:Dentist\\, check-up
LOCATION:Main 
 street 1
END:VEVENT
BEGIN:VEVENT
UID:standup
DTSTART;TZID=Europe/Amsterdam:20261201T093000
DURATION:PT15M
RRULE:FREQ=WEEKLY;BYDAY=MO,WE
EXDATE;TZID=Europe/Amsterdam:20261228T093000
SUMMARY:Stand-up
END:VEVENT
BEGIN:VEVENT
UID:standup
RECURRENCE-ID;TZID=Europe/Amsterdam:20261230T093000
DTSTART;TZID=Europe/Amsterdam:20261230T110000
DTEND;TZID=Europe/Amsterdam:20261230T111500
SUMMARY:Stand-up (moved)
END:VEVENT
BEGIN:VEVENT
UID:holiday
DTSTART;VALUE=DATE:20261231
DTEND;VALUE=DATE:20270101
SUMMARY:New Year's Eve
END:VEVENT
BEGIN:VEVENT
UID:cancelled
DTSTART:20261227T120000Z
DTEND:20261227T130000Z
STATUS:CANCELLED
SUMMARY:Gone
END:VEVENT
END:VCALENDAR
"""


class NotesTest(unittest.TestCase):
    def test_keep_per_widget(self):
        with tempfile.TemporaryDirectory() as folder:
            notes = n.Notes(Path(folder) / "notes.json")
            notes.save("widget:69", "milk\neggs")
            self.assertEqual(n.Notes(Path(folder) / "notes.json").text("widget:69"), "milk\neggs")
            self.assertEqual(notes.text("other"), "")


class ClipboardTest(unittest.TestCase):
    def test_klipper(self):
        class Reply:
            def __init__(self, value):
                self.value = value

            def arguments(self):
                return [self.value]

        class Klipper:
            copied = None

            def call(self, name, *args):
                if name == "getClipboardHistoryMenu":
                    return Reply(["first line\nsecond line", "  ", "x" * 300])
                self.copied = args[0]
        klipper = Klipper()
        board = n.Clipboard(klipper=klipper)
        view = n.clipboard_view(board.items(), board.source, 10)
        self.assertEqual(board.source, "klipper")
        self.assertEqual(view["items"][0], {"index": 0, "text": "first line second line", "lines": 2})
        self.assertEqual(len(view["items"][1]["text"]), 161)
        board.copy("again")
        self.assertEqual(klipper.copied, "again")


class CalendarTest(unittest.TestCase):
    def events(self):
        return n.parse_ics(ICS, local=AMS)

    def test_parse(self):
        events = self.events()
        self.assertEqual(len(events), 4)        # the cancelled one is left out
        dentist = events[0]
        self.assertEqual((dentist["summary"], dentist["location"]), ("Dentist, check-up", "Main street 1"))
        self.assertEqual(events[1]["end"] - events[1]["start"], datetime.timedelta(minutes=15))

    def test_upcoming(self):
        now = datetime.datetime(2026, 12, 23, 12, 0, tzinfo=AMS)
        coming = n.upcoming(self.events(), now, count=10)
        self.assertEqual([(e["summary"], e["start"].strftime("%m-%d %H:%M")) for e in coming], [
            ("Dentist, check-up", "12-28 09:15"),        # the stand-up of the 28th is left out (EXDATE)
            ("Stand-up (moved)", "12-30 11:00"),         # replaces the 09:30 of the 30th
            ("New Year's Eve", "12-31 00:00"),
            ("Stand-up", "01-04 09:30"), ("Stand-up", "01-06 09:30"), ("Stand-up", "01-11 09:30"),
            ("Stand-up", "01-13 09:30"), ("Stand-up", "01-18 09:30"), ("Stand-up", "01-20 09:30"),
            ("Stand-up", "01-25 09:30")])
        view = n.appointment_view(self.events(), now)
        self.assertEqual((view["next"]["summary"], view["next"]["days"], view["next"]["time"]), ("Dentist, check-up", 5, "09:15"))
        self.assertEqual(len(view["later"]), 3)

    def test_rules(self):
        now = datetime.datetime(2026, 12, 23, 12, 0, tzinfo=AMS)

        def rule(start, text, **extra):
            event = {"start": start, "end": start + datetime.timedelta(hours=1), "allDay": False, "summary": "x",
                     "location": "", "rrule": dict(p.split("=") for p in text.split(";")), "exdates": set()}
            return [m.strftime("%Y-%m-%d %H:%M") for m in n.occurrences(event, now, now + datetime.timedelta(days=70))]
        # A daily series from years ago still reaches today
        self.assertEqual(rule(datetime.datetime(2015, 1, 1, 8, 0, tzinfo=AMS), "FREQ=DAILY")[0], "2026-12-24 08:00")
        # Second Tuesday of the month; summer time doesn't move the wall clock
        self.assertEqual(rule(datetime.datetime(2026, 1, 13, 19, 0, tzinfo=AMS), "FREQ=MONTHLY;BYDAY=2TU")[:2],
                         ["2027-01-12 19:00", "2027-02-09 19:00"])
        self.assertEqual(rule(datetime.datetime(2026, 1, 31, 9, 0, tzinfo=AMS), "FREQ=MONTHLY;BYMONTHDAY=-1")[:2],
                         ["2026-12-31 09:00", "2027-01-31 09:00"])
        self.assertEqual(rule(datetime.datetime(2026, 12, 21, 13, 0, tzinfo=AMS), "FREQ=DAILY;COUNT=3"),
                         ["2026-12-23 13:00"])       # the 21st, 22nd and 23rd; only the last ends after now
        self.assertEqual(rule(datetime.datetime(2026, 12, 1, 9, 0, tzinfo=AMS), "FREQ=WEEKLY;UNTIL=20261231T000000Z"),
                         ["2026-12-29 09:00"])
        self.assertEqual(rule(datetime.datetime(2020, 2, 29, 9, 0, tzinfo=AMS), "FREQ=YEARLY"), [])

    def test_home_assistant_and_errors(self):
        events = n.ha_events([{"summary": "Trash", "start": {"date": "2026-12-24"}, "end": {"date": "2026-12-25"}},
                              {"summary": "Call", "start": {"dateTime": "2026-12-24T10:00:00+01:00"},
                               "end": {"dateTime": "2026-12-24T10:30:00+01:00"}}, {"start": {}}], local=AMS)
        now = datetime.datetime(2026, 12, 23, 12, 0, tzinfo=AMS)
        view = n.appointment_view(events, now)
        self.assertEqual((view["next"]["summary"], view["next"]["allDay"], view["next"]["days"]), ("Trash", True, 1))
        self.assertEqual(n.IcsCalendar(lambda url: "<html>").read("https://x")["error"], "notCalendar")
        self.assertEqual(n.IcsCalendar().read("file:///etc/passwd")["error"], "badUrl")
        self.assertEqual(n.IcsCalendar().read("")["error"], "noSource")
        self.assertEqual(n.appointment_view([], now)["next"], None)


class FakeImap:
    def __init__(self, password="right"):
        self.password = password
        self.calls = []

    def login(self, user, password):
        if password != self.password:
            raise imaplib.IMAP4.error("AUTHENTICATIONFAILED")

    def select(self, folder, readonly=False):
        self.calls.append(("select", folder, readonly))
        return ("OK", [b"3"]) if folder == '"INBOX"' else ("NO", [b""])

    def search(self, charset, criteria):
        return "OK", [b"4 7 9"]

    def fetch(self, mail_id, parts):
        self.calls.append(("fetch", parts))
        headers = {b"9": b"From: =?utf-8?q?J=C3=BCrgen?= <j@example.org>\r\nSubject: =?utf-8?b?SMOpbGxv?=\r\n"
                         b"Date: Wed, 23 Dec 2026 10:00:00 +0100\r\n\r\n",
                   b"7": b"From: shop@example.org\r\nSubject: Your order\r\n\r\n"}
        return "OK", [(b"x", headers[mail_id]), b")"]

    def logout(self):
        self.calls.append(("logout",))


class MailTest(unittest.TestCase):
    def test_unread(self):
        imap = FakeImap()
        found = n.Mailbox(lambda host, port: imap).read("imap.example.org", 993, "me", "right", newest=2)
        self.assertEqual(found["unread"], 3)
        self.assertEqual([(m["from"], m["subject"]) for m in found["mails"]],
                         [("Jürgen", "Héllo"), ("shop@example.org", "Your order")])
        self.assertIn(("select", '"INBOX"', True), imap.calls)                  # read-only
        self.assertTrue(all("PEEK" in c[1] for c in imap.calls if c[0] == "fetch"))   # never marks read
        self.assertEqual(imap.calls[-1], ("logout",))
        view = n.mail_view(found, clock=lambda: found["mails"][0]["when"])
        local = time.strftime("%H:%M", time.localtime(found["mails"][0]["when"]))    # any time zone
        self.assertEqual(view["mails"][0]["time"], local)

    def test_errors(self):
        box = n.Mailbox(lambda host, port: FakeImap())
        self.assertEqual(box.read("h", 993, "me", "wrong")["error"], "login")
        self.assertEqual(box.read("h", 993, "me", "right", folder="Nope")["error"], "folder")
        self.assertEqual(box.read("", 993, "me", "x")["error"], "noAccount")

        def unreachable(host, port):
            raise OSError("no route")
        self.assertEqual(n.Mailbox(unreachable).read("h", 993, "me", "x")["error"], "network")


class ClocksTest(unittest.TestCase):
    def test_zones(self):
        zones = n.zone_list("Tokyo=Asia/Tokyo, America/New_York; Nowhere/City")
        self.assertEqual([name for name, _ in zones], ["Tokyo", "New York", "Nowhere/City"])
        now = datetime.datetime(2026, 12, 23, 20, 30, tzinfo=AMS)
        view = n.clocks_view(zones, now)
        tokyo, york, nowhere = view["clocks"]
        self.assertEqual((tokyo["time"], tokyo["day"], tokyo["offset"], tokyo["night"]), ("04:30", "+1", "+8 h", True))
        self.assertEqual((york["time"], york["day"], york["offset"]), ("14:30", "", "-6 h"))
        self.assertTrue(nowhere["unknown"])
        self.assertFalse(n.clocks_view([])["available"])


if __name__ == "__main__":
    unittest.main()
