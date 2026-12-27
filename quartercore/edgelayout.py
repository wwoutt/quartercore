# XENEON EDGE layout and widget settings, stored by Quartercore itself
# Author: wwoutt (2026-11-10), written by Claude (Anthropic)
# License: GPL-3.0 or later
# Modified by wwoutt, 2026-12-23: settings of widget 24 (fan curve)
# Modified by wwoutt, 2026-12-23: settings of widget 25 (AIO)
# Modified by wwoutt, 2026-12-23: settings of widget 26 (power supply rails)
# Modified by wwoutt, 2026-12-23: settings of widget 27 (energy costs)
# Modified by wwoutt, 2026-12-23: settings of widget 28 (RGB effects)
# Modified by wwoutt, 2026-12-23: settings of widgets 29-33
# Modified by wwoutt, 2026-12-23: settings of widgets 34-38
# Modified by wwoutt, 2026-12-23: settings of widgets 39-43
# Modified by wwoutt, 2026-12-23: settings of widgets 44-48
# Modified by wwoutt, 2026-12-23: settings of widgets 49-53
# Modified by wwoutt, 2026-12-23: settings of widgets 54-58 (secret: shown as dots in the editor)
# Modified by wwoutt, 2026-12-23: settings of widgets 59-63
# Modified by wwoutt, 2026-12-23: settings of widgets 64-68
# Modified by wwoutt, 2026-12-23: settings of widgets 69-73
# Modified by wwoutt, 2026-12-23: settings of widgets 74-78
# Modified by wwoutt, 2026-12-24: settings of widgets 79-83
# Modified by wwoutt, 2026-12-24: settings of widgets 84-88
# Modified by wwoutt, 2026-12-24: settings of widgets 89-93
# Modified by wwoutt, 2026-12-24: settings of widgets 94-98
# Modified by wwoutt, 2026-12-24: settings of widgets 99-103
# Modified by wwoutt, 2026-12-24: settings of widgets 104-108
# Modified by wwoutt, 2026-12-24: settings of widgets 109-113
# Modified by wwoutt, 2026-12-24: settings of widgets 114-115
# Modified by wwoutt, 2026-11-11: settings of the own widgets 17-23
# Modified by wwoutt, 2026-11-11: own HTML widgets ("custom": <id>, see customwidgets/)
# Modified by wwoutt, 2026-11-11: room for the tiles of the Home Assistant widgets (JSON)
# Modified by wwoutt, 2026-12-27: pages, more than one of a widget, a grid that fits any screen
#
# The layout lives in ~/.config/Quartercore/xeneon-edge.json, so the native
# kiosk doesn't need OpenLinkHub (roadmap step A). The grid is the one of the
# fork wwoutt/OpenLinkHub (24 x 12 cells on 2560 x 720); the widget settings
# and their limits are those of OpenLinkHub by Nikola Jurkovic
# (ProcessSaveWidget in src/devices/xeneonedge/xeneonedge.go). Unlike
# OpenLinkHub, which has 11 widget areas, every widget can be shown at once.
#
# File: {"version": 1, "columns": 24, "rows": 12,
#        "items": [{"widgetId", "x", "y", "w", "h", "hidden", "settings": {...}}]}
# An own widget has widgetId 0, "custom": its folder name and settings
# {"template": "custom"}; its own settings are kept by customwidgets/.
#
# Since 0.40 a layout can have pages: "pages": [{"name", "when", "from", "to"}],
# and every item can have "page" (0 for the first, left out then) and "copy"
# (2 for the second widget of the same kind, left out for the first). Columns
# and rows follow the screen; 24 x 12 is only the size for the XENEON EDGE.

import copy
import json
import os
import re
from pathlib import Path

from .edge import (AREA_CELLS, COLUMNS, DEFAULT_AREAS, ROWS, WIDGET_DEFAULTS, build_items, grow_down,
                   widget_settings)

VERSION = 1
COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")
GRID = (COLUMNS, ROWS)
GRID_LIMITS = (2, 80)
CELL = (2560 / COLUMNS, 720 / ROWS)     # the size of a cell on the XENEON EDGE, in pixels
MAX_PAGES = 12
MAX_COPIES = 20
# Widgets of these kinds share one source, so a second one shows the same source as the first
SHARED_SOURCE = {"xeneon-" + n for n in (
    "power", "psu-rails", "energy", "cpu-power", "updates", "journal", "logins", "fps", "frametime",
    "steam-friends", "recorder", "aio", "discord", "achievements", "mic-level", "pomodoro", "timers", "game-mode",
    "quiet-mode", "media-player")}
TIME = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
PAGE_WHEN = ("", "game", "time")
CUSTOM_ID = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")


def N_(text):
    """Marks a text for translation; it is translated where it is shown."""
    return text


def layout_path():
    home = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return home / "Quartercore" / "xeneon-edge.json"


def default_layout():
    """The upstream default widgets in the places of the upstream page."""
    items = []
    for area, widget_id in DEFAULT_AREAS.items():
        x, y, w, h = AREA_CELLS[area]
        items.append({"widgetId": widget_id, "x": x, "y": y, "w": w, "h": h, "hidden": False,
                      "measured": True, "settings": widget_settings(widget_id)})
    grow_down(items)
    for item in items:
        item.pop("measured")
    return {"version": VERSION, "columns": COLUMNS, "rows": ROWS, "pages": [new_page()], "items": items}


def new_page(name="", when="", start="09:00", end="17:00"):
    """when: "" (only by hand), "game" (while a Steam game runs) or "time" (between from and to)."""
    return {"name": name, "when": when, "from": start, "to": end}


def from_openlinkhub(areas, layout, profile_areas):
    """Imports the layout of the fork's editor and the widget settings of OpenLinkHub."""
    items = []
    for item in build_items(areas, layout, profile_areas):
        if item["template"] == "custom":
            continue     # HTML widgets aren't shown natively
        items.append({"widgetId": item["widgetId"], "x": item["x"], "y": item["y"], "w": item["w"],
                      "h": item["h"], "hidden": False, "settings": item["settings"]})
    # Hidden widgets of the saved layout keep their place (but not their settings)
    placed = {i["widgetId"] for i in items}
    for item in (layout or {}).get("items") or []:
        widget_id = int(item.get("widgetId") or 0)
        if item.get("hidden") and widget_id in WIDGET_DEFAULTS and widget_id not in placed:
            items.append({"widgetId": widget_id, "x": int(item["x"]), "y": int(item["y"]), "w": int(item["w"]),
                          "h": int(item["h"]), "hidden": True, "settings": widget_settings(widget_id)})
    return {"version": VERSION, "columns": COLUMNS, "rows": ROWS, "pages": [new_page()], "items": items}


def item_key(item):
    if item.get("custom"):
        return "custom:" + item["custom"]
    copy_number = int(item.get("copy") or 1)
    return "widget:%d" % int(item.get("widgetId") or 0) + ("#%d" % copy_number if copy_number > 1 else "")


def free_copy(widget_id, items):
    """The first number no widget of this kind has yet; None when there are enough."""
    used = {int(i.get("copy") or 1) for i in items if not i.get("custom") and i["widgetId"] == widget_id}
    return next((n for n in range(1, MAX_COPIES + 1) if n not in used), None)


def custom_item(widget_id, x, y, w, h, hidden=False):
    return {"widgetId": 0, "custom": widget_id, "x": x, "y": y, "w": w, "h": h, "hidden": hidden,
            "settings": {"template": "custom"}}


def overlaps(a, b):
    return a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]


def fits(item, items, grid=GRID):
    """Inside the grid and not on top of another shown widget of the same page."""
    if item["x"] < 0 or item["y"] < 0 or item["w"] < 1 or item["h"] < 1:
        return False
    if item["x"] + item["w"] > grid[0] or item["y"] + item["h"] > grid[1]:
        return False
    if item.get("hidden"):
        return True
    return not any(o is not item and item_key(o) != item_key(item) and not o.get("hidden")
                   and (o.get("page") or 0) == (item.get("page") or 0) and overlaps(item, o)
                   for o in items)


def free_spot(items, w=4, h=4, grid=GRID, page=0, smaller=True):
    """The first free place for a new widget on a page, top left first; None when the page is full.
    smaller: also a smaller size when the wanted one doesn't fit."""
    items = [i for i in items if (i.get("page") or 0) == page and not i.get("hidden")]
    for size in ((w, h), (4, 4), (4, 2), (2, 2), (1, 1)) if smaller else ((w, h),):
        for y in range(grid[1] - size[1] + 1):
            for x in range(grid[0] - size[0] + 1):
                candidate = {"widgetId": -1, "x": x, "y": y, "w": size[0], "h": size[1], "page": page}
                if fits(candidate, items, grid):
                    return candidate
    return None


def grid_for(width, height):
    """(columns, rows) for a screen, so a cell is about as big as on the XENEON EDGE."""
    low, high = GRID_LIMITS
    return tuple(max(low, min(high, round(size / cell))) for size, cell in zip((width, height), CELL))


def grid_of(layout):
    return layout.get("columns") or COLUMNS, layout.get("rows") or ROWS


def reflow(layout, columns, rows):
    """The layout on another grid. Widgets keep their place and size where they can; others go to a free
    place on their page, and what doesn't fit there to a new page. Nothing is thrown away."""
    grid = (columns, rows)
    out = dict(copy.deepcopy(layout), columns=columns, rows=rows)
    pages = out.setdefault("pages", [new_page()])
    placed, waiting = [], []
    for item in sorted(out["items"], key=lambda i: (i.get("page") or 0, i["y"], i["x"])):
        item["w"], item["h"] = min(item["w"], columns), min(item["h"], rows)
        if item.get("hidden"):
            item["x"], item["y"] = min(item["x"], columns - item["w"]), min(item["y"], rows - item["h"])
            placed.append(item)
        elif fits(item, placed, grid):
            placed.append(item)
        else:
            waiting.append(item)
    for item in waiting:
        page = item.get("page") or 0
        spot = free_spot(placed, item["w"], item["h"], grid, page, smaller=False)
        extra = len(layout.get("pages") or [None])      # the first page this function adds
        while spot is None and extra < MAX_PAGES:
            if extra == len(pages):
                pages.append(new_page())
            spot = free_spot(placed, item["w"], item["h"], grid, extra, smaller=False)
            extra += 1
        if spot is None:
            item.update(x=0, y=0, hidden=True)
        else:
            item.update(x=spot["x"], y=spot["y"])
            set_page(item, spot["page"])
        placed.append(item)
    order = {item_key(i): n for n, i in enumerate(layout["items"])}
    out["items"] = sorted(placed, key=lambda i: order[item_key(i)])
    return out


def set_page(item, page):
    """The first page isn't written, so the file stays readable for older versions."""
    item.pop("page", None)
    if page:
        item["page"] = page


def clean_pages(pages):
    """The pages of a file, with only valid fields; at least one."""
    out = []
    for page in (pages if isinstance(pages, list) else [])[:MAX_PAGES]:
        page = page if isinstance(page, dict) else {}
        entry = new_page(str(page.get("name") or "")[:40])
        if page.get("when") in PAGE_WHEN:
            entry["when"] = page["when"]
        for side in ("from", "to"):
            if TIME.match(str(page.get(side) or "")):
                entry[side] = page[side]
        out.append(entry)
    return out or [new_page()]


def number(value, default):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def load(path=None):
    """The saved layout, or None when there is none (or it can't be read)."""
    path = Path(path or layout_path())
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return parse(data)


def parse(data):
    """A layout from the data of a file; what isn't valid is left out. None when it isn't a layout."""
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        return None
    low, high = GRID_LIMITS
    grid = tuple(min(high, max(low, number(data.get(k), d))) for k, d in (("columns", COLUMNS), ("rows", ROWS)))
    pages = clean_pages(data.get("pages"))
    items, keys = [], set()
    for item in data["items"]:
        if isinstance(item, dict) and item.get("custom"):
            try:
                entry = custom_item(str(item["custom"]), int(item["x"]), int(item["y"]), int(item["w"]),
                                    int(item["h"]), bool(item.get("hidden")))
            except (KeyError, TypeError, ValueError):
                continue
            set_page(entry, min(max(0, number(item.get("page"), 0)), len(pages) - 1))
            if CUSTOM_ID.match(entry["custom"]) and item_key(entry) not in keys and fits(entry, [], grid):
                keys.add(item_key(entry))
                items.append(entry)
            continue
        try:
            widget_id = int(item["widgetId"])
            entry = {"widgetId": widget_id, "x": int(item["x"]), "y": int(item["y"]), "w": int(item["w"]),
                     "h": int(item["h"]), "hidden": bool(item.get("hidden"))}
        except (KeyError, TypeError, ValueError):
            continue
        set_page(entry, min(max(0, number(item.get("page"), 0)), len(pages) - 1))
        if number(item.get("copy"), 1) > 1:
            entry["copy"] = min(MAX_COPIES, number(item["copy"], 1))
        if widget_id in WIDGET_DEFAULTS and item_key(entry) not in keys and fits(entry, [], grid):
            saved = item.get("settings")
            entry["settings"] = widget_settings(widget_id, saved if isinstance(saved, dict) else None)
            entry["settings"]["template"] = widget_settings(widget_id)["template"]
            keys.add(item_key(entry))
            items.append(entry)
    return {"version": VERSION, "columns": grid[0], "rows": grid[1], "pages": pages, "items": items}


def save(layout, path=None):
    path = Path(path or layout_path())
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    # Widget settings can hold passwords and keys: only for the user, from the first byte
    temporary.unlink(missing_ok=True)
    with open(os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as f:
        f.write(json.dumps(layout, ensure_ascii=False, indent=2) + "\n")
    temporary.replace(path)


def shown_items(layout):
    """The items the kiosk shows, in the form edge.build_items gives them."""
    items = []
    for item in layout.get("items") or []:
        if item.get("hidden"):
            continue
        settings = item["settings"]
        items.append({"key": item_key(item), "widgetId": item["widgetId"], "custom": item.get("custom", ""),
                      "template": settings["template"], "name": settings.get("name", item.get("custom", "")),
                      "settings": settings, "hidden": False, "page": item.get("page") or 0,
                      "x": item["x"], "y": item["y"], "w": item["w"], "h": item["h"]})
    return items


# --- widget settings ---
#
# Each field: name, label, kind (color, int, float, text, bool, choice, device,
# channel), and for numbers min/max, for choices the values. "device" and
# "channel" are filled with the devices OpenLinkHub knows.

TEMPERATURE_UNITS = [{"value": "°C", "name": "°C"}, {"value": "°F", "name": "°F"}]
COMMON = [
    {"name": "textColor", "label": N_("Text colour"), "kind": "color"},
    {"name": "subTextColor", "label": N_("Second text colour"), "kind": "color"},
    {"name": "fontSize", "label": N_("Text size"), "kind": "int", "min": 8, "max": 200},
    {"name": "subFontSize", "label": N_("Second text size"), "kind": "int", "min": 8, "max": 100},
    {"name": "hideTitle", "label": N_("Hide the title"), "kind": "bool"},
    {"name": "titleAlign", "label": N_("Title position"), "kind": "choice", "choices": [
        {"value": "", "name": N_("Left")}, {"value": "center", "name": N_("Centre")},
        {"value": "right", "name": N_("Right")}]},
    {"name": "cardColor", "label": N_("Background colour"), "kind": "color"},
    {"name": "cardOpacity", "label": N_("Background (% visible)"), "kind": "int", "min": 0, "max": 100},
    {"name": "cardBorder", "label": N_("Border"), "kind": "bool"},
]
DATA_COLOR = {"name": "dataColor", "label": N_("Colour"), "kind": "color"}
HEADER = {"name": "headerText", "label": N_("Title"), "kind": "text", "max": 80}
UNIT = {"name": "unit", "label": N_("Unit"), "kind": "choice", "choices": TEMPERATURE_UNITS}
DEVICE = {"name": "deviceId", "label": N_("Device"), "kind": "device"}
CHANNEL = {"name": "channelId", "label": N_("Sensor"), "kind": "channel"}
# Pick lists: one "name=Own name" per ticked device; none ticked shows all of them
OUTPUT_PICK = {"name": "outputs", "label": N_("Outputs to show"), "kind": "audioOutputs",
               "pick": True, "rename": True, "max": 4000, "optional": True}
INPUT_PICK = {"name": "inputs", "label": N_("Microphones to show"), "kind": "audioInputs",
              "pick": True, "rename": True, "max": 4000, "optional": True}
MICROPHONE = {"name": "microphone", "label": N_("Microphone"), "kind": "audioInput"}
HIDE = {"name": "hide", "kind": "text", "max": 1000, "optional": True}
COLUMNS_FIELD = {"name": "columns", "label": N_("Columns (0: automatic)"), "kind": "int", "min": 0, "max": 8}


# Ring gauges: yellow and red from a value (0: red from 80 % of the scale, like before)
WARN_LEVELS = [
    {"name": "warnAt", "label": N_("Yellow from (0: off)"), "kind": "int", "min": 0, "max": 50000},
    {"name": "alarmAt", "label": N_("Red from (0: 80 % of the scale)"), "kind": "int", "min": 0, "max": 50000},
]


def rows_pick(choices):
    """Which lines a widget shows; none ticked shows all of them."""
    return {"name": "rows", "label": N_("Lines to show"), "kind": "rows", "pick": True, "max": 400, "optional": True,
            "choices": [{"value": v, "name": n} for v, n in choices]}


def maximum(top):
    return {"name": "max", "label": N_("Maximum of the scale"), "kind": "int", "min": 1, "max": top}


HOUR_FORMAT = {"name": "hourFormat", "label": N_("Time format"), "kind": "choice",
               "choices": [{"value": "", "name": N_("24 hours")}, {"value": "12", "name": N_("12 hours (AM/PM)")}]}

FIELDS = {
    "xeneon-clock": [
        dict(HOUR_FORMAT), {"name": "showSeconds", "label": N_("Show seconds"), "kind": "bool"},
        {"name": "dateFormat", "label": N_("Date"), "kind": "choice", "choices": [
            {"value": "", "name": N_("Weekday, day and month")}, {"value": "long", "name": N_("Weekday and full date")},
            {"value": "short", "name": N_("Short (numbers)")}, {"value": "none", "name": N_("Don't show")}]},
        {"name": "left", "label": N_("Time: from the left (px)"), "kind": "int", "min": 0, "max": 1000},
        {"name": "top", "label": N_("Time: from the top (px)"), "kind": "int", "min": 0, "max": 500},
        {"name": "subLeft", "label": N_("Date: from the left (px)"), "kind": "int", "min": 0, "max": 1000},
        {"name": "subTop", "label": N_("Date: below the time (px)"), "kind": "int", "min": 0, "max": 500},
    ],
    "xeneon-weather": [
        {"name": "city", "label": N_("City"), "kind": "text", "max": 100},
        {"name": "country", "label": N_("Country"), "kind": "text", "max": 100, "optional": True},
        {"name": "latitude", "label": N_("Latitude"), "kind": "float", "min": -90, "max": 90},
        {"name": "longitude", "label": N_("Longitude"), "kind": "float", "min": -180, "max": 180},
        UNIT,
        {"name": "refreshInterval", "label": N_("Refresh every (minutes)"), "kind": "int", "min": 5, "max": 120},
        {"name": "hideForecast", "label": N_("Hide the forecast"), "kind": "bool"},
    ],
    "xeneon-media-player": [DATA_COLOR, {"name": "hideControls", "label": N_("Hide the buttons"), "kind": "bool"},
                            {"name": "player", "label": N_("Player"), "kind": "mediaPlayer"}],
    "xeneon-battery-status": [DATA_COLOR, {"name": "batteryDevice", "label": N_("Device"), "kind": "battery"},
                              {"name": "batteries", "label": N_("Or several devices"), "kind": "batteries", "pick": True,
                               "rename": True, "max": 4000, "optional": True},
                              {"name": "lowAt", "label": N_("Red from (%)"), "kind": "int", "min": 1, "max": 99}],
    "xeneon-calendar": [DATA_COLOR, {"name": "weekStart", "label": N_("Week starts on"), "kind": "choice",
                                     "choices": [{"value": 0, "name": N_("Monday")}, {"value": 1, "name": N_("Sunday")}]},
                        {"name": "weekNumbers", "label": N_("Week numbers"), "kind": "bool"}],
    "xeneon-memory": [DATA_COLOR, HEADER, {"name": "showSwap", "label": N_("Show swap"), "kind": "bool"},
                      {"name": "fullAt", "label": N_("Red from (% full, 0: off)"), "kind": "int", "min": 0, "max": 100}],
    "xeneon-storage": [DATA_COLOR, HEADER, {"name": "mountPoint", "label": N_("File system"), "kind": "mount"},
                       {"name": "mounts", "label": N_("Or several file systems"), "kind": "mounts", "pick": True,
                        "rename": True, "max": 4000, "optional": True},
                       {"name": "fullAt", "label": N_("Red from (% full, 0: off)"), "kind": "int", "min": 0, "max": 100},
                       {"name": "storageSensor", "label": N_("Drive temperatures"), "kind": "storageSensor"}, UNIT],
    "xeneon-temperature-history": [
        DATA_COLOR, HEADER, UNIT, maximum(1000),
        {"name": "source", "label": N_("Source"), "kind": "choice",
         "choices": [{"value": "cpu", "name": N_("CPU")}, {"value": "gpu", "name": N_("GPU")},
                     {"value": "device", "name": N_("Device sensor")}]},
        dict(DEVICE, showIf="source=device"), dict(CHANNEL, showIf="source=device"),
        {"name": "historyMinutes", "label": N_("Minutes shown"), "kind": "int", "min": 1, "max": 30},
    ],
    "xeneon-cooling-overview": [DATA_COLOR, HEADER, UNIT, maximum(50000), DEVICE],
    "xeneon-profile-shortcuts": [DATA_COLOR, HEADER, dict(DEVICE, kind="profileDevice")],
    "xeneon-device-temp": [DATA_COLOR, HEADER, UNIT, maximum(1000), DEVICE, CHANNEL] + WARN_LEVELS,
    "xeneon-device-rpm": [DATA_COLOR, HEADER, maximum(50000), DEVICE, CHANNEL] + WARN_LEVELS,
    "xeneon-cpu-temp": [DATA_COLOR, HEADER, UNIT, maximum(1000)] + WARN_LEVELS,
    "xeneon-gpu-temp": [DATA_COLOR, HEADER, UNIT, maximum(1000)] + WARN_LEVELS,
    "xeneon-cpu-load": [DATA_COLOR, HEADER, maximum(100)] + WARN_LEVELS,
    "xeneon-gpu-load": [DATA_COLOR, HEADER, maximum(100)] + WARN_LEVELS,
    # Quartercore's own widgets
    "xeneon-network": [
        DATA_COLOR, {"name": "uploadColor", "label": N_("Upload colour"), "kind": "color"}, HEADER,
        {"name": "interface", "label": N_("Network connection"), "kind": "netInterface"},
        {"name": "rateUnit", "label": N_("Speed in"), "kind": "choice",
         "choices": [{"value": "bytes", "name": N_("Bytes (MB/s)")}, {"value": "bits", "name": N_("Bits (Mbit/s)")}]},
        {"name": "historySeconds", "label": N_("Seconds in the graph"), "kind": "int", "min": 10, "max": 600},
    ],
    "xeneon-power": [
        DATA_COLOR, HEADER, {"name": "deviceId", "label": N_("Power supply"), "kind": "psuDevice"},
        {"name": "pricePerKwh", "label": N_("Price per kWh"), "kind": "float", "min": 0, "max": 100},
        {"name": "currency", "label": N_("Currency"), "kind": "text", "max": 8, "optional": True},
        {"name": "historyMinutes", "label": N_("Minutes in the graph"), "kind": "int", "min": 1, "max": 60},
    ],
    "xeneon-gpu-details": [DATA_COLOR, HEADER, UNIT, rows_pick([
        ("load", N_("Load")), ("memory", N_("Memory")), ("temperature", N_("Temperature")), ("power", N_("Power")),
        ("fan", N_("Fan")), ("clock", N_("Clock")), ("memoryClock", N_("Memory clock"))])],
    "xeneon-homeassistant": [
        DATA_COLOR, dict(HEADER, optional=True),
        {"name": "entities", "label": N_("Entities"), "kind": "haEntities", "max": 20000, "optional": True},
        {"name": "refreshSeconds", "label": N_("Refresh every (seconds)"), "kind": "int", "min": 2, "max": 300},
    ],
    "xeneon-ha-buttons": [
        DATA_COLOR, dict(HEADER, optional=True),
        {"name": "entities", "label": N_("Entities"), "kind": "haEntities", "max": 20000, "optional": True},
        {"name": "refreshSeconds", "label": N_("Refresh every (seconds)"), "kind": "int", "min": 2, "max": 300},
    ],
    "xeneon-processes": [
        DATA_COLOR, HEADER,
        {"name": "sortBy", "label": N_("Sort by"), "kind": "choice",
         "choices": [{"value": "cpu", "name": N_("CPU")}, {"value": "memory", "name": N_("Memory")}]},
        {"name": "count", "label": N_("Number of processes"), "kind": "int", "min": 1, "max": 15},
        dict(HIDE, label=N_("Hide programs (separated by commas)")),
    ],
    "xeneon-system": [DATA_COLOR, HEADER, rows_pick([
        ("host", N_("Computer")), ("os", N_("System")), ("kernel", N_("Kernel")), ("cpu", N_("Processor")),
        ("uptime", N_("Running for")), ("load", N_("Load (1, 5, 15 min)")), ("processes", N_("Processes"))])],
    "xeneon-fan-curve": [
        DATA_COLOR, HEADER,
        {"name": "profile", "label": N_("Temperature profile"), "kind": "fanProfile"},
        {"name": "curve", "label": N_("Curve"), "kind": "choice",
         "choices": [{"value": "fans", "name": N_("Fans")}, {"value": "pump", "name": N_("Pump")}]},
    ],
    "xeneon-rgb-brightness": [DATA_COLOR, HEADER],
    "xeneon-fan-grid": [DATA_COLOR, HEADER, maximum(50000), dict(DEVICE, label=N_("Device (empty: all)"))],
    "xeneon-sensors": [
        DATA_COLOR, HEADER, UNIT, dict(DEVICE, label=N_("Device (empty: all)")),
        {"name": "warnAt", "label": N_("Warn from (°C)"), "kind": "int", "min": 20, "max": 100}],
    "xeneon-firmware": [DATA_COLOR, HEADER],
    "xeneon-cpu-cores": [DATA_COLOR, HEADER],
    "xeneon-cpu-clocks": [DATA_COLOR, HEADER],
    "xeneon-cpu-power": [
        DATA_COLOR, HEADER,
        {"name": "historySeconds", "label": N_("Seconds in the graph"), "kind": "int", "min": 10, "max": 600}],
    "xeneon-disk-health": [DATA_COLOR, HEADER],
    "xeneon-updates": [
        DATA_COLOR, HEADER, {"name": "checkHours", "label": N_("Check every (hours)"), "kind": "int", "min": 1, "max": 48}],
    "xeneon-containers": [DATA_COLOR, HEADER, {"name": "runningOnly", "label": N_("Only running containers"),
                                               "kind": "bool"}],
    "xeneon-board-temps": [
        DATA_COLOR, HEADER, UNIT,
        {"name": "warnAt", "label": N_("Warn from (°C)"), "kind": "int", "min": 20, "max": 120}],
    "xeneon-voltages": [DATA_COLOR, HEADER],
    "xeneon-logins": [
        DATA_COLOR, HEADER, {"name": "hours", "label": N_("Hours back"), "kind": "int", "min": 1, "max": 168}],
    "xeneon-kernel": [DATA_COLOR, HEADER],
    "xeneon-fps": [
        DATA_COLOR, HEADER,
        {"name": "logFolder", "label": N_("MangoHud log folder (empty: from MangoHud.conf)"), "kind": "text", "max": 300,
         "optional": True},
        {"name": "seconds", "label": N_("Seconds in the graph"), "kind": "int", "min": 5, "max": 120}],
    "xeneon-frametime": [
        DATA_COLOR, HEADER,
        {"name": "logFolder", "label": N_("MangoHud log folder (empty: from MangoHud.conf)"), "kind": "text", "max": 300,
         "optional": True}],
    "xeneon-steam": [DATA_COLOR, HEADER],
    "xeneon-steam-launcher": [
        DATA_COLOR, HEADER, {"name": "count", "label": N_("Games"), "kind": "int", "min": 1, "max": 20}],
    "xeneon-steam-friends": [
        DATA_COLOR, HEADER,
        {"name": "apiKey", "label": N_("Steam Web API key"), "kind": "text", "max": 64, "optional": True, "secret": True},
        {"name": "steamId", "label": N_("SteamID64 (empty: find it)"), "kind": "text", "max": 20, "optional": True},
        {"name": "show", "label": N_("Show"), "kind": "choice", "choices": [
            {"value": "all", "name": N_("All friends")}, {"value": "online", "name": N_("Online friends")},
            {"value": "playing", "name": N_("Friends in a game")}]}],
    "xeneon-power-profile": [DATA_COLOR, HEADER],
    "xeneon-game-mode": [
        DATA_COLOR, HEADER,
        {"name": "fanProfile", "label": N_("Fan profile"), "kind": "fanProfileOptional"},
        {"name": "normalProfile", "label": N_("Normal profile"), "kind": "fanProfile"}],
    "xeneon-ping": [
        DATA_COLOR, HEADER,
        {"name": "host", "label": N_("Server (name or address)"), "kind": "text", "max": 253},
        {"name": "port", "label": N_("Port (0: ping)"), "kind": "int", "min": 0, "max": 65535}],
    "xeneon-discord": [
        DATA_COLOR, HEADER,
        {"name": "clientId", "label": N_("Discord app client ID"), "kind": "text", "max": 32, "optional": True},
        {"name": "clientSecret", "label": N_("Discord app client secret"), "kind": "text", "max": 64,
         "optional": True, "secret": True}],
    "xeneon-twitch": [
        DATA_COLOR, HEADER,
        {"name": "channels", "label": N_("Channels (separated by commas)"), "kind": "text", "max": 1000,
         "optional": True},
        {"name": "clientId", "label": N_("Twitch app client ID"), "kind": "text", "max": 64, "optional": True},
        {"name": "clientSecret", "label": N_("Twitch app client secret"), "kind": "text", "max": 64,
         "optional": True, "secret": True}],
    "xeneon-achievements": [
        DATA_COLOR, HEADER,
        {"name": "apiKey", "label": N_("Steam Web API key"), "kind": "text", "max": 64, "optional": True, "secret": True},
        {"name": "steamId", "label": N_("SteamID64 (empty: find it)"), "kind": "text", "max": 20, "optional": True}],
    "xeneon-release": [
        DATA_COLOR, HEADER,
        {"name": "appId", "label": N_("Steam app ID (from the store link)"), "kind": "text", "max": 12,
         "optional": True},
        {"name": "gameName", "label": N_("Name (empty: from Steam)"), "kind": "text", "max": 80, "optional": True},
        {"name": "releaseDate", "label": N_("Date YYYY-MM-DD (empty: from Steam)"), "kind": "text", "max": 10,
         "optional": True}],
    "xeneon-wishlist": [
        DATA_COLOR, HEADER,
        {"name": "minDiscount", "label": N_("Lowest discount (%)"), "kind": "int", "min": 1, "max": 100},
        {"name": "maxPrice", "label": N_("Highest price (0: any)"), "kind": "float", "min": 0, "max": 100000},
        {"name": "steamId", "label": N_("SteamID64 (empty: find it)"), "kind": "text", "max": 20, "optional": True}],
    "xeneon-controllers": [DATA_COLOR, HEADER],
    "xeneon-tasks": [
        DATA_COLOR, HEADER,
        {"name": "listEntity", "label": N_("Home Assistant to-do list (empty: own list)"), "kind": "text", "max": 255,
         "optional": True},
        {"name": "hideDone", "label": N_("Hide finished tasks"), "kind": "bool"}],
    "xeneon-pomodoro": [
        DATA_COLOR, HEADER,
        {"name": "workMinutes", "label": N_("Work (minutes)"), "kind": "int", "min": 1, "max": 180},
        {"name": "breakMinutes", "label": N_("Break (minutes)"), "kind": "int", "min": 1, "max": 60},
        {"name": "longBreakMinutes", "label": N_("Long break (minutes)"), "kind": "int", "min": 1, "max": 120},
        {"name": "rounds", "label": N_("Rounds before a long break"), "kind": "int", "min": 1, "max": 12},
        {"name": "autoStart", "label": N_("Start the next period by itself"), "kind": "bool"}],
    "xeneon-timers": [
        DATA_COLOR, HEADER,
        {"name": "presets", "label": N_("Timer buttons (minutes, separated by commas)"), "kind": "text", "max": 60}],
    "xeneon-notes": [DATA_COLOR, HEADER],
    "xeneon-clipboard": [
        DATA_COLOR, HEADER, {"name": "count", "label": N_("Entries"), "kind": "int", "min": 3, "max": 30}],
    "xeneon-appointment": [
        DATA_COLOR, HEADER,
        {"name": "icsUrl", "label": N_("Calendar link (iCal, .ics)"), "kind": "text", "max": 2000, "optional": True,
         "secret": True},
        {"name": "calendarEntity", "label": N_("Or a Home Assistant calendar"), "kind": "text", "max": 255,
         "optional": True}],
    "xeneon-mail": [
        DATA_COLOR, HEADER,
        {"name": "imapHost", "label": N_("IMAP server"), "kind": "text", "max": 253, "optional": True},
        {"name": "imapPort", "label": N_("Port (993: TLS, 143: STARTTLS)"), "kind": "int", "min": 1, "max": 65535},
        {"name": "imapUser", "label": N_("User name"), "kind": "text", "max": 254, "optional": True},
        {"name": "imapPassword", "label": N_("Password (an app password)"), "kind": "text", "max": 256,
         "optional": True, "secret": True},
        {"name": "folder", "label": N_("Folder"), "kind": "text", "max": 200}],
    "xeneon-world-clocks": [
        DATA_COLOR, HEADER,
        {"name": "zones", "label": N_("Time zones (e.g. Tokyo=Asia/Tokyo, separated by commas)"), "kind": "text",
         "max": 500},
        {"name": "showSeconds", "label": N_("Show seconds"), "kind": "bool"}, dict(HOUR_FORMAT)],
    "xeneon-date-week": [DATA_COLOR, HEADER],
    "xeneon-countdown": [
        DATA_COLOR, HEADER,
        {"name": "title", "label": N_("What (e.g. Holiday)"), "kind": "text", "max": 80, "optional": True},
        {"name": "date", "label": N_("Date YYYY-MM-DD"), "kind": "text", "max": 10, "optional": True},
        {"name": "time", "label": N_("Time HH:MM (optional)"), "kind": "text", "max": 5, "optional": True},
        {"name": "yearly", "label": N_("Every year (birthday)"), "kind": "bool"}],
    "xeneon-timeline": [
        DATA_COLOR, HEADER,
        {"name": "icsUrl", "label": N_("Calendar link (iCal, .ics)"), "kind": "text", "max": 2000, "optional": True,
         "secret": True},
        {"name": "calendarEntity", "label": N_("Or a Home Assistant calendar"), "kind": "text", "max": 255,
         "optional": True},
        {"name": "firstHour", "label": N_("From (hour)"), "kind": "int", "min": 0, "max": 23},
        {"name": "lastHour", "label": N_("Until (hour)"), "kind": "int", "min": 1, "max": 24}],
    "xeneon-shortcuts": [
        DATA_COLOR, HEADER,
        {"name": "buttons", "label": N_("Buttons: Name=keys:ctrl+c | Name=kde:kwin/Overview | Name=run:konsole"), "kind": "text", "max": 2000},
        COLUMNS_FIELD],
    "xeneon-launcher": [
        DATA_COLOR, HEADER,
        {"name": "apps", "label": N_("Apps (ids like org.kde.konsole or firefox, separated by commas)"),
         "kind": "text", "max": 1000},
        COLUMNS_FIELD, {"name": "hideNames", "label": N_("Hide the names"), "kind": "bool"}],
    "xeneon-windows": [
        DATA_COLOR, HEADER, {"name": "count", "label": N_("Windows"), "kind": "int", "min": 2, "max": 20},
        dict(HIDE, label=N_("Hide programs (separated by commas)"))],
    "xeneon-desktops": [DATA_COLOR, HEADER, {"name": "names", "label": N_("Own names (in order, separated by commas)"),
                                             "kind": "text", "max": 500, "optional": True}],
    "xeneon-spectrum": [DATA_COLOR, HEADER, {"name": "bars", "label": N_("Bars"), "kind": "int", "min": 4, "max": 64}],
    "xeneon-lyrics": [DATA_COLOR, HEADER],
    "xeneon-mic-level": [DATA_COLOR, HEADER, dict(MICROPHONE)],
    "xeneon-speedtest": [DATA_COLOR, HEADER],
    "xeneon-network-devices": [
        DATA_COLOR, HEADER,
        {"name": "names", "label": N_("Names: Name=IP or MAC address | Name=…"), "kind": "text", "max": 4000,
         "optional": True},
        {"name": "onlineOnly", "label": N_("Only devices that are online"), "kind": "bool"},
        {"name": "hidden", "label": N_("Hide (IP or MAC addresses, separated by spaces)"), "kind": "text", "max": 4000,
         "optional": True}],
    "xeneon-connection": [DATA_COLOR, HEADER],
    "xeneon-ha-energy": [
        DATA_COLOR, HEADER,
        {"name": "solarPower", "label": N_("Solar power now (sensor in W or kW)"), "kind": "text", "max": 255,
         "optional": True},
        {"name": "gridPower", "label": N_("Grid power now (+ from the grid, - to the grid)"), "kind": "text",
         "max": 255, "optional": True},
        {"name": "invertGrid", "label": N_("The grid sensor counts the other way round"), "kind": "bool"},
        {"name": "batteryPower", "label": N_("Battery power (+ out of the battery)"), "kind": "text", "max": 255,
         "optional": True},
        {"name": "homePower", "label": N_("Home use now (when left empty: solar + grid + battery)"), "kind": "text",
         "max": 255, "optional": True},
        {"name": "solarToday", "label": N_("Solar energy today (kWh)"), "kind": "text", "max": 255, "optional": True},
        {"name": "importToday", "label": N_("From the grid today (kWh)"), "kind": "text", "max": 255,
         "optional": True},
        {"name": "exportToday", "label": N_("To the grid today (kWh)"), "kind": "text", "max": 255, "optional": True},
        {"name": "refreshSeconds", "label": N_("Refresh every (seconds)"), "kind": "int", "min": 2, "max": 300}],
    "xeneon-thermostat": [
        DATA_COLOR, HEADER,
        {"name": "climateEntity", "label": N_("Thermostat (climate.…)"), "kind": "text", "max": 255, "optional": True},
        {"name": "refreshSeconds", "label": N_("Refresh every (seconds)"), "kind": "int", "min": 2, "max": 300}],
    "xeneon-ha-rooms": [
        DATA_COLOR, HEADER,
        {"name": "rooms", "label": N_("Rooms (Home Assistant areas, separated by commas; empty: all)"),
         "kind": "text", "max": 1000, "optional": True},
        {"name": "refreshSeconds", "label": N_("Refresh every (seconds)"), "kind": "int", "min": 2, "max": 300}],
    "xeneon-ha-scenes": [
        DATA_COLOR, HEADER,
        {"name": "scenes", "label": N_("Scenes or scripts (scene.…, script.…; empty: all scenes)"), "kind": "text",
         "max": 2000, "optional": True},
        {"name": "refreshSeconds", "label": N_("Refresh every (seconds)"), "kind": "int", "min": 2, "max": 300}],
    "xeneon-presence": [
        DATA_COLOR, HEADER,
        {"name": "people", "label": N_("People (person.…; empty: everyone)"), "kind": "text", "max": 1000,
         "optional": True},
        {"name": "hidePictures", "label": N_("Hide the pictures"), "kind": "bool"},
        {"name": "refreshSeconds", "label": N_("Refresh every (seconds)"), "kind": "int", "min": 2, "max": 300}],
    "xeneon-appliances": [
        DATA_COLOR, HEADER,
        {"name": "appliances", "label": N_("Appliances: remaining-time, end-time or status sensors (sensor.…)"),
         "kind": "text", "max": 1000, "optional": True},
        {"name": "notifyDone", "label": N_("Show a message when one is done"), "kind": "bool"},
        {"name": "refreshSeconds", "label": N_("Refresh every (seconds)"), "kind": "int", "min": 2, "max": 300}],
    "xeneon-parcels": [
        DATA_COLOR, HEADER,
        {"name": "parcelEntities", "label": N_("Parcel sensors of Home Assistant (PostNL, DHL, 17TRACK, Parcel …)"),
         "kind": "text", "max": 1000, "optional": True},
        {"name": "hideDelivered", "label": N_("Hide delivered parcels"), "kind": "bool"},
        {"name": "refreshSeconds", "label": N_("Refresh every (seconds)"), "kind": "int", "min": 5, "max": 600}],
    "xeneon-news": [
        DATA_COLOR, HEADER,
        {"name": "feedUrl", "label": N_("News feeds (RSS or Atom addresses, separated by spaces)"), "kind": "text",
         "max": 2000, "optional": True},
        {"name": "count", "label": N_("Headlines"), "kind": "int", "min": 1, "max": 12},
        {"name": "refreshMinutes", "label": N_("Refresh every (minutes)"), "kind": "int", "min": 5, "max": 240}],
    "xeneon-prices": [
        DATA_COLOR, HEADER,
        {"name": "crypto", "label": N_("Crypto (CoinGecko names: bitcoin, ethereum …)"), "kind": "text", "max": 500,
         "optional": True},
        {"name": "currency", "label": N_("Currency for crypto (eur, usd …)"), "kind": "text", "max": 3},
        {"name": "stocks", "label": N_("Stocks (Yahoo Finance symbols: AAPL, ASML.AS …)"), "kind": "text",
         "max": 500, "optional": True},
        {"name": "refreshMinutes", "label": N_("Refresh every (minutes)"), "kind": "int", "min": 2, "max": 240}],
    "xeneon-rain": [
        DATA_COLOR, HEADER,
        {"name": "sameAsWeather", "label": N_("Same place as the weather widget"), "kind": "bool"},
        {"name": "latitude", "label": N_("Latitude"), "kind": "float", "min": -90, "max": 90},
        {"name": "longitude", "label": N_("Longitude"), "kind": "float", "min": -180, "max": 180},
        {"name": "radar", "label": N_("Rain map (Buienradar)"), "kind": "choice",
         "choices": [{"value": "auto", "name": N_("By the place")}, {"value": "NL", "name": N_("Netherlands")},
                     {"value": "BE", "name": N_("Belgium")}, {"value": "none", "name": N_("No map")}]}],
    "xeneon-air": [DATA_COLOR, HEADER,
        {"name": "sameAsWeather", "label": N_("Same place as the weather widget"), "kind": "bool"},
        {"name": "latitude", "label": N_("Latitude"), "kind": "float", "min": -90, "max": 90},
        {"name": "longitude", "label": N_("Longitude"), "kind": "float", "min": -180, "max": 180}],
    "xeneon-sun-moon": [DATA_COLOR, HEADER,
        {"name": "show", "label": N_("Show"), "kind": "choice", "choices": [
            {"value": "both", "name": N_("Sun and moon")}, {"value": "sun", "name": N_("Only the sun")},
            {"value": "moon", "name": N_("Only the moon")}]},
        {"name": "sameAsWeather", "label": N_("Same place as the weather widget"), "kind": "bool"},
        {"name": "latitude", "label": N_("Latitude"), "kind": "float", "min": -90, "max": 90},
        {"name": "longitude", "label": N_("Longitude"), "kind": "float", "min": -180, "max": 180}],
    "xeneon-travel": [
        DATA_COLOR, HEADER,
        {"name": "routes", "label": N_("Routes: Name=from > to | … (addresses, places or lat,lon; by car, without traffic)"),
         "kind": "text", "max": 2000, "optional": True},
        {"name": "travelEntities", "label": N_("Or travel-time sensors of Home Assistant, with traffic (Waze, Google Maps …)"),
         "kind": "text", "max": 1000, "optional": True},
        {"name": "usualMinutes", "label": N_("Usual minutes (more than 20 % longer turns red; 0: off)"), "kind": "int",
         "min": 0, "max": 600},
        {"name": "refreshMinutes", "label": N_("Refresh every (minutes)"), "kind": "int", "min": 5, "max": 120}],
    "xeneon-departures": [
        DATA_COLOR, HEADER,
        {"name": "stop", "label": N_("Stop or station (name, as in the timetable)"), "kind": "text", "max": 200,
         "optional": True},
        {"name": "only", "label": N_("Show"), "kind": "choice",
         "choices": [{"value": "all", "name": N_("Everything")}, {"value": "train", "name": N_("Trains and metro")},
                     {"value": "local", "name": N_("Bus and tram")}]},
        {"name": "lines", "label": N_("Only these lines (e.g. 12, 55)"), "kind": "text", "max": 200, "optional": True},
        {"name": "towards", "label": N_("Only towards (part of the name)"), "kind": "text", "max": 100,
         "optional": True},
        {"name": "count", "label": N_("Departures"), "kind": "int", "min": 1, "max": 12}],
    "xeneon-photos": [
        DATA_COLOR, dict(HEADER, optional=True),
        {"name": "folder", "label": N_("Folder (empty: your Pictures folder)"), "kind": "text", "max": 1000,
         "optional": True},
        {"name": "seconds", "label": N_("Next photo after (seconds)"), "kind": "int", "min": 3, "max": 3600},
        {"name": "shuffle", "label": N_("Random order"), "kind": "bool"},
        {"name": "showName", "label": N_("Show the file name"), "kind": "bool"},
        {"name": "fill", "label": N_("Fill the widget (crop the photo)"), "kind": "bool"}],
    "xeneon-daily": [
        DATA_COLOR, HEADER,
        {"name": "kind", "label": N_("Show"), "kind": "choice",
         "choices": [{"value": "both", "name": N_("A quote and a word, by turns")},
                     {"value": "quote", "name": N_("A quote")}, {"value": "word", "name": N_("A word")}]},
        {"name": "ownFile", "label": N_("Own file instead (one per line: text — author, or word: meaning)"),
         "kind": "text", "max": 1000, "optional": True}],
    "xeneon-web-page": [
        DATA_COLOR, dict(HEADER, optional=True),
        {"name": "url", "label": N_("Address of the page (http or https)"), "kind": "text", "max": 2000,
         "optional": True},
        {"name": "zoom", "label": N_("Zoom (%)"), "kind": "int", "min": 25, "max": 300},
        {"name": "reloadMinutes", "label": N_("Reload every (minutes; 0: never)"), "kind": "int", "min": 0, "max": 1440},
        {"name": "stayOnSite", "label": N_("Stay on this site (links to other sites are blocked)"), "kind": "bool"},
        {"name": "touch", "label": N_("Allow touching the page"), "kind": "bool"}],
    "xeneon-external-ip": [
        DATA_COLOR, HEADER, {"name": "hideIp", "label": N_("Hide the address until tapped"), "kind": "bool"}],
    "xeneon-ping-monitor": [
        DATA_COLOR, HEADER,
        {"name": "targets", "label": N_("Addresses: Name=address | Name=address:port"), "kind": "text", "max": 2000}],
    "xeneon-truenas": [
        DATA_COLOR, HEADER,
        {"name": "url", "label": N_("TrueNAS address (https)"), "kind": "text", "max": 300, "optional": True},
        {"name": "apiKey", "label": N_("TrueNAS API key (read-only user)"), "kind": "text", "max": 300,
         "optional": True, "secret": True},
        {"name": "selfSigned", "label": N_("Accept a self-signed certificate"), "kind": "bool"}],
    "xeneon-cameras": [
        DATA_COLOR, HEADER,
        {"name": "frigateUrl", "label": N_("Frigate address (like http://nas:5000)"), "kind": "text", "max": 300,
         "optional": True},
        {"name": "cameraEntities", "label": N_("Or Home Assistant cameras (camera.…, separated by commas)"),
         "kind": "text", "max": 1000, "optional": True},
        {"name": "refreshSeconds", "label": N_("Refresh every (seconds)"), "kind": "int", "min": 2, "max": 600}],
    "xeneon-doorbell": [
        DATA_COLOR, HEADER,
        {"name": "doorbellEntity", "label": N_("Doorbell (binary_sensor.… or event.…)"), "kind": "text", "max": 255,
         "optional": True},
        {"name": "cameraEntity", "label": N_("Camera (camera.…)"), "kind": "text", "max": 255, "optional": True},
        {"name": "showSeconds", "label": N_("Show the camera for (seconds)"), "kind": "int", "min": 10, "max": 600},
        {"name": "refreshSeconds", "label": N_("Refresh every (seconds)"), "kind": "int", "min": 1, "max": 60}],
    "xeneon-vpn": [DATA_COLOR, HEADER],
    "xeneon-spotify": [
        DATA_COLOR, HEADER,
        {"name": "playlists", "label": N_("Playlists: Name=Spotify link | Name=spotify:playlist:…"), "kind": "text",
         "max": 2000}],
    "xeneon-radio": [
        DATA_COLOR, HEADER,
        {"name": "stations", "label": N_("Stations: Name=https://stream link | Name=…"), "kind": "text", "max": 4000}],
    "xeneon-podcasts": [
        DATA_COLOR, HEADER,
        {"name": "feeds", "label": N_("Podcast feeds (RSS links, separated by spaces)"), "kind": "text", "max": 4000,
         "optional": True},
        {"name": "count", "label": N_("Episodes"), "kind": "int", "min": 1, "max": 20}],
    "xeneon-volumes": [
        DATA_COLOR, HEADER, dict(OUTPUT_PICK), {"name": "showInputs", "label": N_("Microphones too"), "kind": "bool"},
        dict(INPUT_PICK)],
    "xeneon-app-volumes": [
        DATA_COLOR, HEADER,
        {"name": "hideApps", "label": N_("Hide these programs"), "kind": "audioApps", "pick": True, "max": 4000,
         "optional": True}],
    "xeneon-audio-output": [DATA_COLOR, HEADER, dict(OUTPUT_PICK), COLUMNS_FIELD],
    "xeneon-recorder": [
        DATA_COLOR, HEADER,
        {"name": "obsUrl", "label": N_("OBS WebSocket address"), "kind": "text", "max": 200},
        {"name": "obsPassword", "label": N_("OBS WebSocket password"), "kind": "text", "max": 200, "optional": True,
         "secret": True}],
    "xeneon-journal": [
        DATA_COLOR, HEADER, {"name": "hours", "label": N_("Hours back"), "kind": "int", "min": 1, "max": 48},
        dict(HIDE, label=N_("Leave out programs (separated by commas)"))],
    "xeneon-disk-activity": [DATA_COLOR, HEADER, {"name": "disks", "label": N_("Disks to show"), "kind": "disks",
                                                  "pick": True, "rename": True, "max": 2000, "optional": True}],
    "xeneon-swap": [DATA_COLOR, HEADER],
    "xeneon-services": [
        DATA_COLOR, HEADER,
        {"name": "services", "label": N_("Services (comma separated)"), "kind": "text", "max": 400}],
    "xeneon-headset": [DATA_COLOR, HEADER, dict(DEVICE, kind="profileDevice", label=N_("Device (empty: find it)"))],
    "xeneon-microphone": [DATA_COLOR, HEADER, dict(MICROPHONE)],
    "xeneon-battery-alert": [
        DATA_COLOR, HEADER, {"name": "limit", "label": N_("Warn at (%)"), "kind": "int", "min": 1, "max": 99}],
    "xeneon-quiet-mode": [
        DATA_COLOR, HEADER,
        {"name": "quietProfile", "label": N_("Quiet profile"), "kind": "fanProfile"},
        {"name": "normalProfile", "label": N_("Normal profile"), "kind": "fanProfile"},
    ],
    "xeneon-rgb-effects": [
        DATA_COLOR, HEADER,
        {"name": "effects", "label": N_("Effects, comma separated (empty: all)"), "kind": "text", "max": 400,
         "optional": True},
    ],
    "xeneon-energy": [
        DATA_COLOR, HEADER, {"name": "deviceId", "label": N_("Power supply"), "kind": "psuDevice"},
        {"name": "pricePerKwh", "label": N_("Price per kWh"), "kind": "float", "min": 0, "max": 100},
        {"name": "currency", "label": N_("Currency"), "kind": "text", "max": 8, "optional": True},
    ],
    "xeneon-psu-rails": [DATA_COLOR, HEADER, {"name": "deviceId", "label": N_("Power supply"), "kind": "psuDevice"}],
    "xeneon-aio": [
        DATA_COLOR, HEADER, UNIT, dict(DEVICE, label=N_("Device (empty: find it)")),
        {"name": "warnAt", "label": N_("Warn from (°C)"), "kind": "int", "min": 20, "max": 70},
        {"name": "historyMinutes", "label": N_("Minutes in the graph"), "kind": "int", "min": 1, "max": 60},
    ],
}


def fields(template):
    # Own widgets have their own settings (gear button), see customwidgets/
    return [] if template == "custom" else COMMON + FIELDS.get(template, [])


def check_settings(settings):
    """None when the settings are fine, else the label of the first wrong field (like ProcessSaveWidget)."""
    template = settings.get("template")
    for field in fields(template):
        if "showIf" in field:
            key, _, wanted = field["showIf"].partition("=")
            if str(settings.get(key)) != wanted:
                continue
        value = settings.get(field["name"])
        kind = field["kind"]
        if kind == "color":
            if not COLOR.match(str(value or "")):
                return field["label"]
        elif kind in ("int", "float"):
            try:
                number = float(value)
            except (TypeError, ValueError):
                return field["label"]
            if (kind == "int" and number != int(number)) or not field["min"] <= number <= field["max"]:
                return field["label"]
        elif kind in ("text", "haEntities") or field.get("pick"):
            text = str(value or "").strip()
            if (not text and not field.get("optional")) or len(text) > field["max"]:
                return field["label"]
        elif kind == "choice":
            if value not in [c["value"] for c in field["choices"]]:
                return field["label"]
        elif kind in ("device", "profileDevice", "battery", "storageSensor", "netInterface", "psuDevice", "audioInput", "mediaPlayer") \
                and len(str(value or "")) > 128:
            return field["label"]
        elif kind == "mount" and value and not str(value).startswith("/"):
            return field["label"]
        elif kind == "channel":
            try:
                if int(value or 0) < 0:
                    return field["label"]
            except (TypeError, ValueError):
                return field["label"]
    if template == "xeneon-temperature-history" and settings.get("source") == "device" and not settings.get("deviceId"):
        return N_("Device")
    return None


def clean(layout):
    """A copy without the fields only the editor uses."""
    out = copy.deepcopy(layout)
    for item in out["items"]:
        item.pop("key", None)
    return out
