# What the XENEON EDGE widgets 64-68 read and keep
# Author: wwoutt (2026-12-23), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Steam wishlist deals (64), game controllers (65), a task list (66, local or a Home
# Assistant to-do list), a Pomodoro timer (67) and a stopwatch with timers (68). The
# timers run in Quartercore itself, so they keep going when the kiosk rebuilds.

import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path


def _get_json(url, timeout=15):
    request = urllib.request.Request(url, headers={"User-Agent": "Quartercore"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode())


def _config_file(name):
    home = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return home / "Quartercore" / name


def desktop_notify(title, body):
    """A desktop notification (with the desktop's own sound); quietly nothing without a notification service."""
    try:
        from PySide6.QtDBus import QDBusConnection, QDBusInterface
    except ImportError:
        return
    interface = QDBusInterface("org.freedesktop.Notifications", "/org/freedesktop/Notifications",
                               "org.freedesktop.Notifications", QDBusConnection.sessionBus())
    if interface.isValid():
        interface.call("Notify", "Quartercore", 0, "quartercore", title, body, [], {"urgency": 1}, 10000)


# --- Steam wishlist deals (64) ---

class Wishlist:
    """The public Steam wishlist of a user, with the store's current prices (no key needed)."""

    API = "https://api.steampowered.com"

    def __init__(self, fetch=_get_json):
        self.fetch = fetch

    def read(self, steam_id, country):
        if not steam_id:
            return {"error": "noId"}
        try:
            answer = self.fetch("%s/IWishlistService/GetWishlist/v1/?%s" % (
                self.API, urllib.parse.urlencode({"steamid": steam_id})))
            apps = [int(i["appid"]) for i in (answer.get("response") or {}).get("items") or []][:300]
            items = []
            for start in range(0, len(apps), 100):
                query = {"ids": [{"appid": a} for a in apps[start:start + 100]],
                         "context": {"language": "english", "country_code": country or "US"}, "data_request": {}}
                stored = self.fetch("%s/IStoreBrowseService/GetItems/v1/?%s" % (
                    self.API, urllib.parse.urlencode({"input_json": json.dumps(query)})))
                items += (stored.get("response") or {}).get("store_items") or []
        except urllib.error.HTTPError as error:
            return {"error": "private" if error.code in (401, 403) else "network"}
        except (urllib.error.URLError, OSError, ValueError, KeyError, TypeError):
            return {"error": "network"}
        games = []
        for item in items:
            offer = item.get("best_purchase_option") or {}
            if not item.get("name") or not offer:
                continue
            ends = [int(d.get("discount_end_date") or 0) for d in offer.get("active_discounts") or []]
            games.append({"app": int(item.get("appid") or 0), "name": item["name"],
                          "discount": int(offer.get("discount_pct") or 0),
                          "price": offer.get("formatted_final_price") or "",
                          "was": offer.get("formatted_original_price") or "",
                          "ends": min((e for e in ends if e), default=0)})
        return {"games": games, "count": len(apps)}


def price_number(text):
    """12.49 from "12,49€", "$12.49" or "1.299,00 zł"; None without a number."""
    digits = re.sub(r"[^\d.,]", "", str(text or ""))
    if not re.search(r"\d", digits):
        return None
    head, _, tail = digits.replace(",", ".").rpartition(".")
    if head and len(tail) == 2:
        return float(head.replace(".", "") + "." + tail)
    return float((head + tail).replace(".", ""))


def wishlist_view(found, minimum=1, clock=time.time, max_price=0):
    if found is None:
        return {"available": False, "reason": "loading"}
    if found.get("error"):
        return {"available": False, "reason": found["error"]}
    deals = sorted((g for g in found["games"] if g["discount"] >= minimum
                    and (not max_price or (price_number(g.get("price")) or 0) <= max_price)),
                   key=lambda g: (-g["discount"], g["name"]))
    for deal in deals:
        deal["until"] = time.strftime("%d-%m", time.localtime(deal["ends"])) if deal["ends"] > clock() else ""
    return {"available": True, "deals": deals, "count": found["count"]}


# --- game controllers (65) ---

INPUT = Path("/sys/class/input")
POWER_SUPPLY = Path("/sys/class/power_supply")
BUS = {"0003": "usb", "0005": "bluetooth"}
BTN_GAMEPAD = 0x130


def _read(path):
    try:
        return Path(path).read_text().strip()
    except (OSError, UnicodeDecodeError):
        return ""


def has_key(bitmap, code):
    """Whether an input device's key capability bitmap (hex longs, highest first) has a key."""
    words = bitmap.split()
    words.reverse()
    index, bit = divmod(code, 64)
    try:
        return index < len(words) and bool(int(words[index], 16) >> bit & 1)
    except ValueError:
        return False


def controllers(input_root=INPUT, supply_root=POWER_SUPPLY):
    """Game pads the kernel knows (joystick devices with gamepad buttons), with their battery when it has one."""
    batteries = []
    for supply in Path(supply_root).glob("*"):
        if _read(supply / "scope") == "Device" and _read(supply / "type") == "Battery":
            level = _read(supply / "capacity")
            batteries.append((os.path.realpath(supply / "device"), {
                "level": int(level) if level.isdigit() else None,
                "charging": _read(supply / "status") in ("Charging", "Full")}))
    found = {}
    for js in sorted(Path(input_root).glob("js*")):
        device = js / "device"     # the inputN node
        if not has_key(_read(device / "capabilities" / "key"), BTN_GAMEPAD):
            continue
        path = os.path.realpath(device)
        battery = next((b for owner, b in batteries if path.startswith(owner + os.sep)), None)
        name = _read(device / "name") or js.name
        key = _read(device / "uniq") or path.rsplit("/input/", 1)[0]
        if key in found:
            continue
        found[key] = {"name": name, "connection": BUS.get(_read(device / "id" / "bustype"), "other"),
                      "level": battery["level"] if battery else None,
                      "charging": battery["charging"] if battery else False}
    return list(found.values())


def controllers_view(pads):
    return {"available": True, "pads": pads}


# --- task list (66) ---

class LocalTasks:
    """A small task list in ~/.config/Quartercore/tasks.json."""

    def __init__(self, path=None):
        self.path = Path(path or _config_file("tasks.json"))

    def items(self):
        try:
            items = json.loads(self.path.read_text())
            return [i for i in items if isinstance(i, dict) and i.get("summary")]
        except (OSError, ValueError):
            return []

    def _save(self, items):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(items, ensure_ascii=False, indent=1))
        temp.replace(self.path)

    def add(self, summary):
        summary = " ".join(str(summary).split())[:200]
        if summary:
            self._save(self.items() + [{"uid": uuid.uuid4().hex, "summary": summary, "status": "needs_action"}])

    def toggle(self, uid):
        items = self.items()
        for item in items:
            if item["uid"] == uid:
                item["status"] = "needs_action" if item["status"] == "completed" else "completed"
        self._save(items)

    def remove(self, uid):
        self._save([i for i in self.items() if i["uid"] != uid])

    def clear_done(self):
        self._save([i for i in self.items() if i["status"] != "completed"])


def tasks_view(items, source, error="", hide_done=False):
    if error:
        return {"available": False, "reason": error}
    if items is None:
        return {"available": False, "reason": "loading"}
    rows = [{"uid": i.get("uid") or "", "summary": i.get("summary") or "", "done": i.get("status") == "completed"}
            for i in items]
    rows.sort(key=lambda r: r["done"])     # open tasks first, in their own order
    open_count = sum(1 for r in rows if not r["done"])
    if hide_done:
        rows = [r for r in rows if not r["done"]]
    return {"available": True, "source": source, "tasks": rows, "open": open_count}


# --- Pomodoro (67) and stopwatch with timers (68) ---

class Pomodoro:
    """Work and break periods. Times are epoch seconds, so the kiosk counts down smoothly on its own."""

    def __init__(self, clock=time.time):
        self.clock = clock
        self.phase = "work"
        self.ends = 0.0         # while running
        self.left = None        # seconds left while paused; None: the phase hasn't started
        self.round = 1

    def _length(self, settings, phase):
        name = {"work": "workMinutes", "short": "breakMinutes", "long": "longBreakMinutes"}[phase]
        default = {"work": 25, "short": 5, "long": 15}[phase]
        return max(1, int(settings.get(name) or default)) * 60

    @property
    def running(self):
        return self.ends > 0

    def toggle(self, settings):
        if self.running:
            self.left, self.ends = max(0.0, self.ends - self.clock()), 0.0
        else:
            self.ends = self.clock() + (self.left if self.left is not None else self._length(settings, self.phase))

    def reset(self):
        self.phase, self.ends, self.left, self.round = "work", 0.0, None, 1

    def skip(self, settings):
        self._next(settings, start=self.running)

    def _next(self, settings, start):
        rounds = max(1, int(settings.get("rounds") or 4))
        if self.phase == "work":
            self.phase = "long" if self.round >= rounds else "short"
        else:
            self.round = 1 if self.phase == "long" else self.round + 1
            self.phase = "work"
        self.left = None
        self.ends = self.clock() + self._length(settings, self.phase) if start else 0.0

    def tick(self, settings):
        """The phase that just ended (and the next one starts by itself), or None."""
        if self.running and self.clock() >= self.ends:
            ended = self.phase
            self._next(settings, start=bool(settings.get("autoStart", True)))
            return ended
        return None

    def view(self, settings):
        total = self._length(settings, self.phase)
        left = self.ends - self.clock() if self.running else (self.left if self.left is not None else total)
        return {"available": True, "phase": self.phase, "running": self.running, "endsAt": self.ends * 1000,
                "left": max(0, round(left)), "total": total, "round": self.round,
                "rounds": max(1, int(settings.get("rounds") or 4))}


def minute_list(text):
    """"1, 5, 10, 25" -> [1, 5, 10, 25]: the timer buttons, at most 6, each 1-600 minutes."""
    out = []
    for part in str(text or "").replace(";", ",").split(","):
        try:
            value = float(part.strip().replace(",", "."))
        except ValueError:
            continue
        if 0 < value <= 600 and value not in out:
            out.append(value)
    return out[:6]


class Clocks:
    """A stopwatch with laps, and countdown timers that ring until tapped away."""

    def __init__(self, clock=time.time):
        self.clock = clock
        self.started = 0.0      # while the stopwatch runs
        self.elapsed = 0.0      # time before the last start
        self.laps = []
        self.timers = []

    def toggle_stopwatch(self):
        if self.started:
            self.elapsed += self.clock() - self.started
            self.started = 0.0
        else:
            self.started = self.clock()

    def lap(self):
        if self.started:
            total = self.elapsed + self.clock() - self.started
            self.laps = ([total] + self.laps)[:20]

    def reset_stopwatch(self):
        self.started, self.elapsed, self.laps = 0.0, 0.0, []

    def add_timer(self, minutes):
        if 0 < minutes <= 600 and len(self.timers) < 8:
            self.timers.append({"id": uuid.uuid4().hex[:8], "minutes": minutes, "ends": self.clock() + minutes * 60,
                                "ringing": False})

    def remove_timer(self, timer_id):
        self.timers = [t for t in self.timers if t["id"] != timer_id]

    def tick(self):
        """Timers that ran out just now."""
        done = []
        for timer in self.timers:
            if not timer["ringing"] and self.clock() >= timer["ends"]:
                timer["ringing"] = True
                done.append(timer)
        return done

    def view(self, presets):
        return {"available": True, "running": bool(self.started), "startedAt": self.started * 1000,
                "elapsed": self.elapsed * 1000, "laps": [lap * 1000 for lap in self.laps], "presets": presets,
                "timers": [{"id": t["id"], "minutes": t["minutes"], "endsAt": t["ends"] * 1000, "ringing": t["ringing"]}
                           for t in self.timers]}
