# What the XENEON EDGE widgets 74-78 show and do
# Author: wwoutt (2026-12-23), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Date with week number (74), a countdown to a date of your own (75), today's agenda as
# a timeline (76), shortcut buttons (77: key combinations, KDE shortcuts, commands, links)
# and an app launcher with the apps' own icons (78).
#
# Commands and apps start without a shell (the words split like a shell would, but no
# pipes, variables or ';'), from the user's own widget settings only.

import datetime
import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path

from . import notewidgets as notes


# --- date with week number (74) ---

def date_view(now=None):
    now = now or datetime.datetime.now()
    year, week, weekday = now.isocalendar()
    start = datetime.date(now.year, 1, 1)
    days_in_year = (datetime.date(now.year + 1, 1, 1) - start).days
    day = now.timetuple().tm_yday
    return {"available": True, "day": now.day, "month": now.month, "year": now.year, "weekday": weekday,
            "week": week, "weekYear": year, "dayOfYear": day, "daysInYear": days_in_year,
            "yearPart": day / days_in_year, "iso": now.strftime("%Y-%m-%d")}


# --- countdown to a date (75) ---

def parse_day(text):
    try:
        return datetime.date.fromisoformat(str(text or "").strip())
    except ValueError:
        return None


def countdown_view(settings, now=None):
    now = now or datetime.datetime.now()
    day = parse_day(settings.get("date"))
    if day is None:
        return {"available": False, "reason": "noDate"}
    clock = str(settings.get("time") or "").strip()
    found = re.fullmatch(r"(\d{1,2}):(\d{2})", clock)
    valid = bool(found) and int(found.group(1)) < 24 and int(found.group(2)) < 60
    hour, minute = (int(found.group(1)), int(found.group(2))) if valid else (0, 0)
    target = datetime.datetime.combine(day, datetime.time(hour, minute))
    yearly = bool(settings.get("yearly"))
    years = None
    if yearly:
        # Birthdays and holidays: the next time this date comes around (29 February: the 28th)
        def this_year(year):
            try:
                return target.replace(year=year)
            except ValueError:
                return target.replace(year=year, day=28)
        moment = this_year(now.year)
        if moment.date() < now.date():
            moment = this_year(now.year + 1)
        years = moment.year - day.year
        target = moment
    seconds = (target - now).total_seconds()
    today = target.date() == now.date()
    return {"available": True, "title": str(settings.get("title") or "").strip(),
            "days": max(0, (target.date() - now.date()).days), "today": today, "past": seconds < 0 and not today,
            "targetAt": target.timestamp() * 1000, "hasTime": valid, "years": years,
            "date": target.strftime("%d-%m-%Y")}


# --- today's agenda as a timeline (76) ---

def timeline_view(events, now, first_hour=8, last_hour=20, error=""):
    if error:
        return {"available": False, "reason": error}
    if events is None:
        return {"available": False, "reason": "loading"}
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    tomorrow = midnight + datetime.timedelta(days=1)
    whole, timed = [], []
    for event in events:
        length = event["end"] - event["start"]
        for moment in notes.occurrences(event, midnight, tomorrow):
            end = moment + length
            if event["allDay"]:
                whole.append(event["summary"] or "?")
                continue
            start_minute = max(0, (moment.astimezone(now.tzinfo) - midnight).total_seconds() / 60)
            end_minute = min(24 * 60, (end.astimezone(now.tzinfo) - midnight).total_seconds() / 60)
            if end_minute <= start_minute:
                end_minute = start_minute + 15
            timed.append({"summary": event["summary"] or "?", "location": event["location"],
                          "start": start_minute, "end": end_minute,
                          "time": moment.astimezone(now.tzinfo).strftime("%H:%M") + "–" +
                          end.astimezone(now.tzinfo).strftime("%H:%M")})
    timed.sort(key=lambda e: e["start"])
    # Side by side when appointments overlap
    lanes = []
    for event in timed:
        lane = next((i for i, last in enumerate(lanes) if last <= event["start"]), None)
        if lane is None:
            lane = len(lanes)
            lanes.append(0)
        lanes[lane] = event["end"]
        event["lane"] = lane
    first = min([first_hour * 60] + [e["start"] for e in timed])
    last = max([last_hour * 60] + [e["end"] for e in timed])
    first, last = int(first // 60) * 60, min(24 * 60, int(-(-last // 60)) * 60)
    return {"available": True, "allDay": sorted(set(whole)), "events": timed, "lanes": max(1, len(lanes)),
            "from": first, "to": last, "now": (now - midnight).total_seconds() / 60}


# --- shortcut buttons (77) ---

# Linux key codes (input-event-codes.h) for key combinations through ydotool
KEY_CODES = {"esc": 1, "minus": 12, "equal": 13, "backspace": 14, "tab": 15, "enter": 28, "return": 28, "ctrl": 29,
             "control": 29, "shift": 42, "alt": 56, "space": 57, "capslock": 58, "super": 125, "meta": 125,
             "win": 125, "altgr": 100, "print": 99, "home": 102, "up": 103, "pageup": 104, "left": 105,
             "right": 106, "end": 107, "down": 108, "pagedown": 109, "insert": 110, "delete": 111, "mute": 113,
             "volumedown": 114, "volumeup": 115, "pause": 119, "next": 163, "playpause": 164, "previous": 165,
             "stop": 166}
KEY_CODES.update({str(n): n + 1 for n in range(1, 10)})
KEY_CODES["0"] = 11
KEY_CODES.update(zip("qwertyuiop", range(16, 26)))
KEY_CODES.update(zip("asdfghjkl", range(30, 39)))
KEY_CODES.update(zip("zxcvbnm", range(44, 51)))
KEY_CODES.update({"f%d" % n: 58 + n for n in range(1, 11)})
KEY_CODES.update({"f11": 87, "f12": 88})


def key_codes(combo):
    """'ctrl+shift+t' -> [29, 42, 20], or None when a key isn't known."""
    codes = [KEY_CODES.get(k.strip().lower()) for k in str(combo).split("+") if k.strip()]
    return codes if codes and None not in codes else None


def parse_buttons(text):
    """'Terminal=run:konsole | Copy=keys:ctrl+c' -> [{label, kind, target}] (at most 12)."""
    buttons = []
    for part in re.split(r"\s*[|\n]\s*", str(text or "")):
        label, _, action = part.partition("=")
        kind, _, target = action.strip().partition(":")
        kind, label, target = kind.strip().lower(), label.strip(), target.strip()
        if not label or kind not in ("keys", "kde", "run", "open") or not target:
            continue
        if kind == "keys" and key_codes(target) is None:
            kind = "bad"
        buttons.append({"label": label[:30], "kind": kind, "target": target})
    return buttons[:12]


def ydotool_socket(env=os.environ):
    for path in (env.get("YDOTOOL_SOCKET"), os.path.join(env.get("XDG_RUNTIME_DIR") or "/nonexistent", ".ydotool_socket"),
                 "/tmp/.ydotool_socket"):
        if path and os.path.exists(path):
            return path
    return None


def key_tool(env=os.environ, which=shutil.which):
    """How key combinations can be sent here: ydotool (with its daemon), xdotool on X11, or None."""
    if which("ydotool") and ydotool_socket(env):
        return "ydotool"
    if env.get("XDG_SESSION_TYPE") == "x11" and which("xdotool"):
        return "xdotool"
    return None


def key_command(tool, combo):
    if tool == "ydotool":
        codes = key_codes(combo)
        return ["ydotool", "key"] + ["%d:1" % c for c in codes] + ["%d:0" % c for c in reversed(codes)]
    if tool == "xdotool":
        return ["xdotool", "key", "--clearmodifiers", "+".join(
            {"ctrl": "ctrl", "super": "super", "win": "super", "meta": "super"}.get(k.lower(), k)
            for k in combo.split("+"))]
    return None


def split_command(text):
    try:
        words = shlex.split(text)
    except ValueError:
        return None
    return words or None


def buttons_view(buttons, tool):
    rows = [dict(b, works=b["kind"] != "bad" and (b["kind"] != "keys" or tool is not None)) for b in buttons]
    return {"available": bool(rows), "buttons": rows, "keyTool": tool or ""}


# --- app launcher (78) ---

FIELD_CODES = re.compile(r"%[fFuUdDnNvmk]")


def application_dirs(env=os.environ):
    home = Path(env.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    data = [Path(p) for p in (env.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":") if p]
    extra = [home / "flatpak" / "exports" / "share", Path("/var/lib/flatpak/exports/share")]
    return [d / "applications" for d in dict.fromkeys([home] + data + extra)]


def read_desktop(path):
    entry, section = {}, None
    try:
        lines = Path(path).read_text(errors="replace").splitlines()
    except OSError:
        return None
    for line in lines:
        line = line.strip()
        if line.startswith("["):
            section = line
            continue
        if section != "[Desktop Entry]" or "=" not in line:
            continue
        key, _, value = line.partition("=")
        entry.setdefault(key.strip(), value.strip())
    if entry.get("Type", "Application") != "Application" or not entry.get("Exec"):
        return None
    return entry


def find_app(name, dirs=None):
    """A desktop file by its id ('org.kde.konsole'), file name or, failing that, the end of its id ('firefox')."""
    name = name.strip()
    if not name:
        return None
    wanted = name if name.endswith(".desktop") else name + ".desktop"
    files = {}
    for folder in dirs or application_dirs():
        try:
            for path in folder.rglob("*.desktop"):
                files.setdefault(str(path.relative_to(folder)).replace("/", "-"), path)
        except OSError:
            continue
    path = files.get(wanted) or next((p for i, p in sorted(files.items()) if i.lower() == wanted.lower()), None) \
        or next((p for i, p in sorted(files.items()) if i.lower().endswith("." + wanted.lower())), None)
    if path is None:
        return None
    entry = read_desktop(path)
    if entry is None:
        return None
    return {"id": path.stem, "name": entry.get("Name") or path.stem, "icon": entry.get("Icon") or "",
            "exec": entry["Exec"], "terminal": entry.get("Terminal") == "true", "path": str(path)}


def launch_words(app):
    """The Exec line without its field codes, as words for a process (no shell)."""
    line = app["exec"].replace("%%", "\0")
    line = line.replace("%i", ("--icon " + shlex.quote(app["icon"])) if app["icon"] else "")
    line = line.replace("%c", shlex.quote(app["name"]))
    line = FIELD_CODES.sub("", line).replace("\0", "%")
    words = split_command(line)
    if words and app.get("terminal"):
        terminal = next((t for t in ("konsole", "gnome-terminal", "xterm") if shutil.which(t)), None)
        if terminal is None:
            return None
        words = [terminal, "-e"] + words
    return words


def launcher_view(apps, missing):
    return {"available": bool(apps), "apps": [{"id": a["id"], "name": a["name"], "icon": a["icon"]} for a in apps],
            "missing": missing}


def start_detached(words):
    """Starts a program apart from Quartercore (it keeps running when Quartercore stops)."""
    if not words:
        return False
    try:
        subprocess.Popen(words, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
        return True
    except OSError:
        return False


def make_icon_provider():
    """image://appicon/<name or path>: the icon of the desktop's icon theme, for the launcher."""
    from PySide6.QtCore import QSize
    from PySide6.QtGui import QIcon
    from PySide6.QtQuick import QQuickImageProvider

    class AppIcons(QQuickImageProvider):
        def __init__(self):
            super().__init__(QQuickImageProvider.ImageType.Pixmap)

        def requestPixmap(self, name, size, requested):
            name = name.split("?")[0]
            icon = QIcon(name) if name.startswith("/") else QIcon.fromTheme(name)
            if icon.isNull():
                icon = QIcon.fromTheme("application-x-executable")
            side = max(requested.width(), requested.height(), 64)
            pixmap = icon.pixmap(QSize(side, side))
            if size is not None:
                size.setWidth(pixmap.width())
                size.setHeight(pixmap.height())
            return pixmap
    return AppIcons()
