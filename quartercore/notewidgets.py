# What the XENEON EDGE widgets 69-73 read and keep
# Author: wwoutt (2026-12-23), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# A notepad (69), clipboard history (70), the next appointment with a countdown (71, from
# an iCalendar link or a Home Assistant calendar), unread e-mail over IMAP (72) and
# world clocks (73). Only the standard library: zoneinfo, imaplib and email.

import datetime
import email.header
import email.parser
import email.utils
import imaplib
import json
import os
import re
import socket
import ssl
import time
import urllib.error
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def _config_file(name):
    home = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return home / "Quartercore" / name


# --- notepad (69) ---

class Notes:
    """One text per notepad widget, in ~/.config/Quartercore/notes.json."""

    def __init__(self, path=None):
        self.path = Path(path or _config_file("notes.json"))
        try:
            self.texts = {k: str(v) for k, v in json.loads(self.path.read_text()).items()}
        except (OSError, ValueError, AttributeError):
            self.texts = {}

    def text(self, key):
        return self.texts.get(key, "")

    def save(self, key, text):
        text = str(text)[:20000]
        if self.texts.get(key, "") == text:
            return
        self.texts[key] = text
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(self.texts, ensure_ascii=False))
        temp.replace(self.path)


# --- clipboard history (70) ---

class Clipboard:
    """KDE's clipboard history (Klipper, on the session bus) when it's there; otherwise the
    texts this program sees on the clipboard (on Wayland only while one of its windows has focus)."""

    def __init__(self, klipper=None):
        self.own = []
        self.klipper = klipper
        if klipper is None:
            try:
                from PySide6.QtDBus import QDBusConnection, QDBusInterface
                interface = QDBusInterface("org.kde.klipper", "/klipper", "org.kde.klipper.klipper",
                                           QDBusConnection.sessionBus())
                self.klipper = interface if interface.isValid() else False
            except ImportError:
                self.klipper = False
        if not self.klipper:
            from PySide6.QtGui import QGuiApplication
            if isinstance(QGuiApplication.instance(), QGuiApplication):
                self.board = QGuiApplication.clipboard()
                self.board.dataChanged.connect(self._copied)

    def _copied(self):
        text = self.board.text()
        if text.strip():
            self.own = ([text] + [t for t in self.own if t != text])[:50]

    def items(self):
        if self.klipper:
            reply = self.klipper.call("getClipboardHistoryMenu")
            found = reply.arguments() if reply else []
            if found and isinstance(found[0], list):
                return [str(t) for t in found[0] if str(t).strip()]
            return []
        return list(self.own)

    def copy(self, text):
        if self.klipper:
            self.klipper.call("setClipboardContents", text)
        elif getattr(self, "board", None) is not None:
            self.board.setText(text)

    @property
    def source(self):
        return "klipper" if self.klipper else "own"


def clipboard_view(items, source, count=10):
    rows = []
    for index, text in enumerate(items[:count]):
        line = " ".join(text.split())
        rows.append({"index": index, "text": line[:160] + ("…" if len(line) > 160 else ""),
                     "lines": text.count("\n") + 1})
    return {"available": True, "source": source, "items": rows}


# --- next appointment (71) ---

def unfold(text):
    return re.sub(r"\r?\n[ \t]", "", text).splitlines()


def _unescape(value):
    return re.sub(r"\\([\\;,nN])", lambda m: "\n" if m.group(1) in "nN" else m.group(1), value)


def parse_line(line):
    """'DTSTART;TZID=Europe/Amsterdam:20261224T150000' -> ('DTSTART', {'TZID': ...}, '20261224T150000')."""
    head, _, value = line.partition(":")
    parts = head.split(";")
    params = {}
    for part in parts[1:]:
        name, _, param = part.partition("=")
        params[name.upper()] = param.strip('"')
    return parts[0].upper(), params, value


def parse_time(value, params, local):
    """An aware datetime and whether it's a whole day."""
    value = value.strip()
    if params.get("VALUE") == "DATE" or re.fullmatch(r"\d{8}", value):
        day = datetime.datetime.strptime(value[:8], "%Y%m%d")
        return day.replace(tzinfo=local), True
    stamp = datetime.datetime.strptime(value[:15], "%Y%m%dT%H%M%S")
    if value.endswith("Z"):
        return stamp.replace(tzinfo=datetime.timezone.utc), False
    try:
        zone = ZoneInfo(params["TZID"]) if params.get("TZID") else local
    except (ZoneInfoNotFoundError, ValueError):
        zone = local
    return stamp.replace(tzinfo=zone), False


def parse_ics(text, local=None):
    """The events of an iCalendar file: dicts with start, end, allDay, summary, location, rrule, exdates."""
    local = local or datetime.datetime.now().astimezone().tzinfo
    events, event, moved = [], None, {}
    for line in unfold(text):
        name, params, value = parse_line(line)
        if name == "BEGIN" and value.upper() == "VEVENT":
            event = {"summary": "", "location": "", "exdates": set(), "rrule": None}
        elif name == "END" and value.upper() == "VEVENT" and event is not None:
            if "start" in event and event.get("status") != "CANCELLED":
                if "end" not in event:
                    event["end"] = event["start"] + (datetime.timedelta(days=1) if event["allDay"]
                                                     else event.pop("duration", datetime.timedelta(0)))
                if event.get("recurrenceId"):
                    moved.setdefault(event.get("uid"), set()).add(event["recurrenceId"])
                events.append(event)
            event = None
        elif event is not None:
            try:
                if name == "DTSTART":
                    event["start"], event["allDay"] = parse_time(value, params, local)
                elif name == "DTEND":
                    event["end"] = parse_time(value, params, local)[0]
                elif name == "DURATION":
                    event["duration"] = parse_duration(value)
                elif name == "SUMMARY":
                    event["summary"] = _unescape(value)
                elif name == "LOCATION":
                    event["location"] = _unescape(value)
                elif name == "RRULE":
                    event["rrule"] = dict(p.split("=", 1) for p in value.upper().split(";") if "=" in p)
                elif name == "EXDATE":
                    for part in value.split(","):
                        event["exdates"].add(parse_time(part, params, local)[0])
                elif name == "RECURRENCE-ID":
                    event["recurrenceId"] = parse_time(value, params, local)[0]
                elif name == "UID":
                    event["uid"] = value
                elif name == "STATUS":
                    event["status"] = value.upper()
            except ValueError:
                continue
    # A moved occurrence replaces the one of its series on that day
    for event in events:
        if event["rrule"] and event.get("uid") in moved:
            event["exdates"] |= moved[event["uid"]]
    return events


def parse_duration(value):
    found = re.fullmatch(r"([+-])?P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", value.strip())
    if not found:
        raise ValueError(value)
    sign, weeks, days, hours, minutes, seconds = found.groups()
    span = datetime.timedelta(weeks=int(weeks or 0), days=int(days or 0), hours=int(hours or 0),
                              minutes=int(minutes or 0), seconds=int(seconds or 0))
    return -span if sign == "-" else span


WEEKDAYS = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]


def _month_days(year, month, byday, bymonthday, start_day):
    """Days of a month a MONTHLY rule picks."""
    import calendar
    last = calendar.monthrange(year, month)[1]
    if bymonthday:
        days = []
        for d in bymonthday:
            d = int(d)
            d = last + d + 1 if d < 0 else d
            if 1 <= d <= last:
                days.append(d)
        return sorted(days)
    if byday:
        days = []
        for spec in byday:
            found = re.fullmatch(r"([+-]?\d+)?(MO|TU|WE|TH|FR|SA|SU)", spec)
            if not found:
                continue
            weekday = WEEKDAYS.index(found.group(2))
            matches = [d for d in range(1, last + 1) if datetime.date(year, month, d).weekday() == weekday]
            if found.group(1):
                n = int(found.group(1))
                if -len(matches) <= n <= len(matches) and n != 0:
                    days.append(matches[n - 1 if n > 0 else n])
            else:
                days += matches
        return sorted(days)
    return [start_day] if start_day <= last else []


def occurrences(event, after, before, limit=2000):
    """Start times of an event (or its series) that end after `after` and start before `before`."""
    start, length = event["start"], event["end"] - event["start"]
    rule = event.get("rrule")
    if not rule:
        return [start] if start + length > after and start < before else []
    freq = rule.get("FREQ")
    interval = max(1, int(rule.get("INTERVAL") or 1))
    count = int(rule["COUNT"]) if rule.get("COUNT", "").isdigit() else None
    until = None
    if rule.get("UNTIL"):
        try:
            until = parse_time(rule["UNTIL"], {}, start.tzinfo)[0]
        except ValueError:
            pass
    byday = [d for d in rule.get("BYDAY", "").split(",") if d]
    bymonthday = [d for d in rule.get("BYMONTHDAY", "").split(",") if d]
    found, made = [], 0
    wall = start.replace(tzinfo=None)

    def at(day):
        # Same wall clock time in the event's own zone, also across daylight saving changes
        return datetime.datetime.combine(day, wall.time()).replace(tzinfo=start.tzinfo)

    period = 0
    if count is None and after > start:
        # Skip the periods long gone, so a daily series from years ago still reaches today
        gone = (after - start).days
        steps = {"DAILY": gone, "WEEKLY": gone // 7, "MONTHLY": gone // 31, "YEARLY": gone // 366}.get(freq, 0)
        period = max(0, steps // interval - 1)
    while made < limit:
        if freq == "DAILY":
            candidates = [at(wall.date() + datetime.timedelta(days=period * interval))]
        elif freq == "WEEKLY":
            week = wall.date() - datetime.timedelta(days=wall.weekday()) + datetime.timedelta(weeks=period * interval)
            days = sorted(WEEKDAYS.index(d[-2:]) for d in byday if d[-2:] in WEEKDAYS) or [wall.weekday()]
            candidates = [at(week + datetime.timedelta(days=d)) for d in days]
        elif freq == "MONTHLY":
            month_index = wall.month - 1 + period * interval
            year, month = wall.year + month_index // 12, month_index % 12 + 1
            candidates = [at(datetime.date(year, month, d)) for d in _month_days(year, month, byday, bymonthday, wall.day)]
        elif freq == "YEARLY":
            year = wall.year + period * interval
            try:
                candidates = [at(wall.date().replace(year=year))]
            except ValueError:      # 29 February
                candidates = []
        else:
            return [start] if start + length > after and start < before else []
        period += 1
        for moment in candidates:
            if moment < start:
                continue
            if (until and moment > until) or moment >= before:
                return found
            made += 1
            if count is not None and made > count:
                return found
            if moment not in event["exdates"] and moment + length > after:
                found.append(moment)
    return found


def upcoming(events, now, days=60, count=5):
    """The next appointments (also the one going on now)."""
    before = now + datetime.timedelta(days=days)
    found = []
    for event in events:
        length = event["end"] - event["start"]
        for moment in occurrences(event, now, before):
            found.append({"start": moment, "end": moment + length, "allDay": event["allDay"],
                          "summary": event["summary"] or "?", "location": event["location"]})
    found.sort(key=lambda e: e["start"])
    return found[:count]


class IcsCalendar:
    def __init__(self, fetch=None):
        self.fetch = fetch or self._download

    @staticmethod
    def _download(url):
        if url.startswith("webcal://"):
            url = "https://" + url[len("webcal://"):]
        request = urllib.request.Request(url, headers={"User-Agent": "Quartercore"})
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.read(5_000_000).decode("utf-8", errors="replace")

    def read(self, url):
        if not url:
            return {"error": "noSource"}
        if not re.match(r"(https?|webcal)://", url):
            return {"error": "badUrl"}
        try:
            text = self.fetch(url)
        except urllib.error.HTTPError as error:
            return {"error": "refused" if error.code in (401, 403, 404) else "network"}
        except (urllib.error.URLError, OSError, ValueError):
            return {"error": "network"}
        if "BEGIN:VCALENDAR" not in text[:2000].upper():
            return {"error": "notCalendar"}
        return {"events": parse_ics(text)}


def ha_events(items, local=None):
    """Home Assistant's /api/calendars/<entity> answer as events."""
    local = local or datetime.datetime.now().astimezone().tzinfo
    events = []
    for item in items or []:
        start, end = item.get("start") or {}, item.get("end") or {}
        try:
            if "dateTime" in start:
                first = datetime.datetime.fromisoformat(start["dateTime"])
                last = datetime.datetime.fromisoformat(end.get("dateTime") or start["dateTime"])
                whole = False
            else:
                first = datetime.datetime.fromisoformat(start["date"]).replace(tzinfo=local)
                last = datetime.datetime.fromisoformat(end.get("date") or start["date"]).replace(tzinfo=local)
                whole = True
        except (KeyError, ValueError, TypeError):
            continue
        events.append({"start": first, "end": last, "allDay": whole, "summary": item.get("summary") or "",
                       "location": item.get("location") or "", "rrule": None, "exdates": set()})
    return events


def appointment_view(events, now, error=""):
    if error:
        return {"available": False, "reason": error}
    if events is None:
        return {"available": False, "reason": "loading"}
    coming = upcoming(events, now)
    if not coming:
        return {"available": True, "next": None, "later": []}

    def row(e):
        local = e["start"].astimezone(now.tzinfo)
        days = (local.date() - now.date()).days
        return {"summary": e["summary"], "location": e["location"], "allDay": e["allDay"],
                "time": "" if e["allDay"] else local.strftime("%H:%M"), "days": days,
                "date": local.strftime("%d-%m"), "now": e["start"] <= now < e["end"],
                "seconds": max(0, int((e["start"] - now).total_seconds()))}
    first = row(coming[0])
    first["startsAt"] = coming[0]["start"].timestamp() * 1000
    return {"available": True, "next": first, "later": [row(e) for e in coming[1:4]]}


# --- unread e-mail (72) ---

def _header(value):
    parts = []
    for text, charset in email.header.decode_header(value or ""):
        if isinstance(text, bytes):
            try:
                text = text.decode(charset or "utf-8", errors="replace")
            except LookupError:
                text = text.decode("utf-8", errors="replace")
        parts.append(text)
    return " ".join("".join(parts).split())


class Mailbox:
    """Counts unread mail over IMAP and reads the newest senders and subjects; never marks anything read."""

    def __init__(self, connect=None):
        self.connect = connect or self._connect

    @staticmethod
    def _connect(host, port):
        if port == 993:
            return imaplib.IMAP4_SSL(host, port, ssl_context=ssl.create_default_context(), timeout=20)
        imap = imaplib.IMAP4(host, port, timeout=20)
        imap.starttls(ssl_context=ssl.create_default_context())     # never send the password in plain text
        return imap

    def read(self, host, port, user, password, folder="INBOX", newest=4):
        if not host or not user or not password:
            return {"error": "noAccount"}
        try:
            imap = self.connect(host, int(port or 993))
        except (OSError, imaplib.IMAP4.error, ssl.SSLError, socket.timeout):
            return {"error": "network"}
        try:
            try:
                imap.login(user, password)
            except imaplib.IMAP4.error:
                return {"error": "login"}
            kind, _ = imap.select('"%s"' % folder.replace('"', ""), readonly=True)
            if kind != "OK":
                return {"error": "folder"}
            kind, data = imap.search(None, "UNSEEN")
            ids = data[0].split() if kind == "OK" and data and data[0] else []
            mails = []
            for mail_id in reversed(ids[-newest:]):
                kind, parts = imap.fetch(mail_id, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
                raw = next((p[1] for p in parts or [] if isinstance(p, tuple)), b"")
                headers = email.parser.BytesHeaderParser().parsebytes(raw)
                name, address = email.utils.parseaddr(_header(headers.get("From")))
                when = email.utils.parsedate_to_datetime(headers["Date"]) if headers.get("Date") else None
                mails.append({"from": name or address, "subject": _header(headers.get("Subject")),
                              "when": when.timestamp() if when else 0})
            return {"unread": len(ids), "mails": mails}
        except (OSError, imaplib.IMAP4.error, ssl.SSLError, ValueError, TypeError):
            return {"error": "network"}
        finally:
            try:
                imap.logout()
            except (OSError, imaplib.IMAP4.error):
                pass


def mail_view(found, clock=time.time):
    if found is None:
        return {"available": False, "reason": "loading"}
    if found.get("error"):
        return {"available": False, "reason": found["error"]}
    today = time.strftime("%Y%m%d", time.localtime(clock()))
    rows = []
    for mail in found["mails"]:
        when = time.localtime(mail["when"]) if mail["when"] else None
        rows.append({"from": mail["from"], "subject": mail["subject"],
                     "time": "" if not when else time.strftime("%H:%M" if time.strftime("%Y%m%d", when) == today
                                                               else "%d-%m", when)})
    return {"available": True, "unread": found["unread"], "mails": rows}


# --- world clocks (73) ---

def zone_list(text):
    """'Europe/Amsterdam, Tokyo=Asia/Tokyo' -> [(name, zone)]; a name before '=' is the label."""
    out = []
    for part in re.split(r"[,;\n]+", text or ""):
        label, _, zone = part.strip().rpartition("=")
        zone = zone.strip()
        if not zone:
            continue
        try:
            info = ZoneInfo(zone)
        except (ZoneInfoNotFoundError, ValueError):
            out.append((label.strip() or zone, None))
            continue
        out.append((label.strip() or zone.rsplit("/", 1)[-1].replace("_", " "), info))
    return out[:8]


def clock_text(moment, seconds=False, twelve=False):
    """09:41, 09:41:05, or with twelve 9:41 AM (AM/PM the same in every language)."""
    if not twelve:
        return moment.strftime("%H:%M:%S" if seconds else "%H:%M")
    hour = moment.hour % 12 or 12
    return "%d:%02d%s %s" % (hour, moment.minute, ":%02d" % moment.second if seconds else "",
                             "AM" if moment.hour < 12 else "PM")


def clocks_view(zones, now=None, seconds=False, twelve=False):
    now = now or datetime.datetime.now().astimezone()
    here = now.utcoffset()
    rows = []
    for name, zone in zones:
        if zone is None:
            rows.append({"name": name, "unknown": True})
            continue
        there = now.astimezone(zone)
        days = (there.date() - now.date()).days
        hours = (there.utcoffset() - here).total_seconds() / 3600
        rows.append({"name": name, "unknown": False, "time": clock_text(there, seconds, twelve),
                     "day": "+1" if days > 0 else "-1" if days < 0 else "",
                     "offset": "" if hours == 0 else "%+g h" % hours,
                     "night": not 7 <= there.hour < 22})
    return {"available": bool(rows), "clocks": rows}
