# XENEON EDGE layout editor: the saved layout, editing it, and widget settings
# Author: wwoutt (2026-11-10), written by Claude (Anthropic)
# License: GPL-3.0 or later
# Modified by wwoutt, 2026-12-23: temperature profiles as a choice (fan curve widget)
# Modified by wwoutt, 2026-11-12: other devices' batteries (batteries.py) in the battery choice
#
# Owns ~/.config/Quartercore/xeneon-edge.json (see edgelayout.py) and gives the
# kiosk its widgets. The first time, it takes over the layout of the fork's
# web editor and the widget settings of OpenLinkHub when OpenLinkHub has them;
# otherwise it starts with the upstream default widgets. Changes are a draft
# until they are saved; the kiosk shows them right after saving.
# Modified by wwoutt, 2026-11-11: own HTML widgets (customwidgets/) can be added
# Modified by wwoutt, 2026-12-27: pages, copies, undo and redo, backups, export and import;
# what every widget does and its group, for the window with all widgets

import copy
import json
import os
import time

from PySide6.QtCore import Property, QObject, QTimer, QUrl, QUrlQuery, Signal, Slot
from PySide6.QtDBus import QDBusConnection
from PySide6.QtNetwork import QNetworkRequest

from . import edgelayout as store
from . import layoutfiles as files
from . import desktopwidgets as desktop
from . import media
from . import systemwidgets as system
from . import sensors
from .batteries import other_batteries
from . import widgetcatalog
from .edge import WIDGET_DEFAULTS, real_temperatures, widget_settings

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"


def N_(text):
    """Marks a text for translation; it is translated where it is shown."""
    return text


WIDGET_NAMES = {1: N_("Date / Time"), 2: N_("Weather"), 3: N_("Media Player"), 4: N_("Battery Status"),
                5: N_("Calendar"), 6: N_("CPU Temp"), 7: N_("CPU Load"), 8: N_("GPU Temp"), 9: N_("GPU Load"),
                10: N_("Device Temperature"), 11: N_("Device RPM"), 12: N_("Temperature History"),
                13: N_("Cooling Overview"), 14: N_("Profile Shortcuts"), 15: N_("Memory Usage"),
                16: N_("Storage Overview"), 17: N_("Network"), 18: N_("Power"), 19: N_("GPU Details"),
                20: N_("Home Assistant"), 21: N_("Top Processes"), 22: N_("System Info"),
                23: N_("Home Assistant Buttons"), 24: N_("Fan Curve"), 25: N_("AIO Cooler"), 26: N_("Power Supply Rails"), 27: N_("Energy Costs"), 28: N_("RGB Effects"), 29: N_("RGB Brightness"),
                30: N_("Headset"), 31: N_("Microphone"), 32: N_("Battery Alert"), 33: N_("Quiet Mode"),
                34: N_("Fan Grid"), 35: N_("Temperature Sensors"), 36: N_("Firmware"), 37: N_("CPU Cores"),
                38: N_("CPU Clocks"), 39: N_("CPU Power"), 40: N_("Disk Health"), 41: N_("Disk Activity"),
                42: N_("Swap"), 43: N_("Services"), 44: N_("Updates"), 45: N_("Containers"),
                46: N_("Board Temperatures"), 47: N_("Voltages"), 48: N_("System Log Errors"), 49: N_("Logins"),
                50: N_("Kernel and Drivers"), 51: N_("FPS"), 52: N_("Frame Times"), 53: N_("Steam"),
                54: N_("Steam Launcher"), 55: N_("Steam Friends"), 56: N_("Power Profile"), 57: N_("Game Mode"),
                58: N_("Recording"), 59: N_("Ping"), 60: N_("Discord"), 61: N_("Twitch"),
                62: N_("Achievements"), 63: N_("Release Countdown"), 64: N_("Wishlist Deals"),
                65: N_("Controllers"), 66: N_("Tasks"), 67: N_("Pomodoro"), 68: N_("Stopwatch and Timers"),
                69: N_("Notepad"), 70: N_("Clipboard History"), 71: N_("Next Appointment"), 72: N_("Unread Mail"),
                73: N_("World Clocks"), 74: N_("Date and Week"), 75: N_("Countdown"), 76: N_("Today's Timeline"),
                77: N_("Shortcut Buttons"), 78: N_("App Launcher"), 79: N_("Window Switcher"),
                80: N_("Virtual Desktops"), 81: N_("Device Volume"), 82: N_("Program Volume"),
                83: N_("Audio Output"), 84: N_("Music Spectrum"), 85: N_("Lyrics"),
                86: N_("Spotify Playlists"), 87: N_("Internet Radio"), 88: N_("Podcasts"),
                89: N_("Microphone Level"), 90: N_("Speed Test"), 91: N_("Network Devices"),
                92: N_("Connection"), 93: N_("VPN"), 94: N_("External IP"), 95: N_("Ping Monitor"),
                96: N_("TrueNAS"), 97: N_("Cameras"), 98: N_("Doorbell"), 99: N_("Energy"),
                100: N_("Thermostat"), 101: N_("Lights per Room"), 102: N_("Scenes"), 103: N_("Who Is Home"),
                104: N_("Appliances"), 105: N_("Parcels"), 106: N_("News"), 107: N_("Prices"), 108: N_("Rain"),
                109: N_("Air and Pollen"), 110: N_("Sun and Moon"), 111: N_("Travel Time"), 112: N_("Departures"),
                113: N_("Photos"), 114: N_("Quote of the Day"), 115: N_("Web Page")}
WATCH_INTERVAL_MS = 3000
UNDO_STEPS = 100
SAME_EDIT_SECONDS = 1.5      # typing in one field is one step


def keyed(layout, names=None):
    """The layout items with the fields the editor uses; names: own widget id -> name."""
    items = []
    for item in layout["items"]:
        item = copy.deepcopy(item)
        item["key"] = store.item_key(item)
        item["template"] = item["settings"]["template"]
        item["page"] = item.get("page") or 0
        item["copy"] = item.get("copy") or 1
        if item.get("custom"):
            item["name"] = (names or {}).get(item["custom"], item["custom"])
        else:
            item["custom"] = ""
            item["name"] = WIDGET_NAMES.get(item["widgetId"], item["settings"].get("name", ""))
        items.append(item)
    return items


def stored(item):
    """An editor item as it goes into the layout file."""
    out = {k: copy.deepcopy(item[k]) for k in ("widgetId", "x", "y", "w", "h", "hidden", "settings")}
    if item.get("custom"):
        out["custom"] = item["custom"]
    if (item.get("copy") or 1) > 1:
        out["copy"] = item["copy"]
    store.set_page(out, item.get("page") or 0)
    return out


class EdgeEditor(QObject):
    changed = Signal()
    # Separate from changed, so selecting a widget doesn't rebuild the preview (and stop a drag)
    selectionChanged = Signal()
    savedChanged = Signal()
    choicesChanged = Signal()
    citiesFound = Signal("QVariantList")

    def __init__(self, backend, edge, parent=None, path=None, custom_widgets=None):
        super().__init__(parent or backend)
        self.backend = backend
        self.edge = edge
        self.custom_widgets = custom_widgets
        if custom_widgets is not None:
            custom_widgets.changed.connect(self._custom_changed)
        self.path = path or store.layout_path()
        self.geocoding_url = os.environ.get("QUARTERCORE_GEOCODING_URL") or GEOCODING_URL
        self._saved = None
        self._draft = []
        self._pages = [store.new_page()]
        self._grid = store.GRID
        self._page = 0
        self._undo, self._redo = [], []
        self._last = None               # the draft after the last edit
        self._last_tag, self._last_at = None, 0.0
        self._import = None
        self._selected = ""
        self._stats = {}
        self._battery = {}
        self._fan_profiles = []
        self._mtime = None
        self._choices_version = 0
        self.watch_timer = QTimer(self, interval=WATCH_INTERVAL_MS, timeout=self._watch)
        self.watch_timer.start()
        layout = store.load(self.path)
        if layout is None:
            self._use(store.default_layout(), write=False)
            self.importFromOpenLinkHub(only_if_new=True)
        else:
            self._use(layout, write=False)

    # --- the saved layout ---

    def _names(self):
        return {w["id"]: w["name"] for w in (self.custom_widgets.widgets if self.custom_widgets else [])}

    def _shown(self, layout):
        items = store.shown_items(layout)
        names = self._names()
        for item in items:
            if item["custom"]:
                item["name"] = names.get(item["custom"], item["custom"])
        return items

    def _custom_changed(self):
        """Own widgets were installed, removed or renamed: new names and add menu."""
        names = self._names()
        for item in self._draft:
            if item.get("custom"):
                item["name"] = names.get(item["custom"], item["custom"])
        if self._saved is not None:
            self.edge.set_items(self._shown(self._saved), self._saved["pages"], store.grid_of(self._saved))
        self._last = self._state()
        self.changed.emit()
        self.selectionChanged.emit()

    def _use(self, layout, write=True):
        if write:
            files.make_backup(self.path)
            store.save(store.clean(layout), self.path)
            self._mtime = self._file_time()
        else:
            self._undo, self._redo = [], []
        self._saved = layout
        self._take(layout)
        self._last = self._state()
        self.edge.set_items(self._shown(layout), layout["pages"], store.grid_of(layout))
        self.edge.set_preview_items([])
        self.changed.emit()
        self.selectionChanged.emit()
        self.savedChanged.emit()

    def _take(self, layout):
        """Makes a layout the draft."""
        self._draft = keyed(layout, self._names())
        self._pages = copy.deepcopy(layout.get("pages") or [store.new_page()])
        self._grid = store.grid_of(layout)
        self._page = min(self._page, len(self._pages) - 1)

    def _layout(self):
        """The draft as a layout."""
        return {"version": store.VERSION, "columns": self._grid[0], "rows": self._grid[1],
                "pages": copy.deepcopy(self._pages), "items": [stored(i) for i in self._draft]}

    def _file_time(self):
        try:
            return os.path.getmtime(self.path)
        except OSError:
            return None

    def _watch(self):
        """Another program (or a second Quartercore) changed the file: load it, unless there are edits."""
        current = self._file_time()
        if current is None or current == self._mtime:
            return
        self._mtime = current
        if self.dirty:
            return
        layout = store.load(self.path)
        if layout is not None:
            self._use(layout, write=False)

    # --- properties for QML ---

    @Property("QVariantList", notify=changed)
    def items(self):
        return self._draft

    @Property(bool, notify=changed)
    def dirty(self):
        return self._draft != keyed(self._saved, self._names()) or self._pages != self._saved["pages"] \
            or self._grid != store.grid_of(self._saved)

    @Property(int, notify=changed)
    def columns(self):
        return self._grid[0]

    @Property(int, notify=changed)
    def rows(self):
        return self._grid[1]

    @Property("QVariantList", notify=changed)
    def pages(self):
        return self._pages

    @Property(int, notify=changed)
    def page(self):
        """The page the editor shows."""
        return self._page

    @Property(bool, notify=changed)
    def canUndo(self):
        return bool(self._undo)

    @Property(bool, notify=changed)
    def canRedo(self):
        return bool(self._redo)

    @Property(str, notify=selectionChanged)
    def selected(self):
        return self._selected

    @Property("QVariantMap", notify=selectionChanged)
    def selectedItem(self):
        return next((i for i in self._draft if i["key"] == self._selected), {})

    @Property("QVariantList", notify=changed)
    def available(self):
        """All built-in and own widgets, with what they do and how many the layout has."""
        count = {}
        for item in self._draft:
            kind = item.get("custom") or item["widgetId"]
            count[kind] = count.get(kind, 0) + 1
        found = []
        for k in sorted(WIDGET_DEFAULTS):
            category, description = widgetcatalog.WIDGETS[k]
            found.append({"id": k, "custom": "", "name": self.tr(WIDGET_NAMES[k]), "category": category,
                          "description": self.tr(description), "count": count.get(k, 0)})
        for w in self.custom_widgets.widgets if self.custom_widgets else []:
            found.append({"id": 0, "custom": w["id"], "name": w["name"], "category": "own",
                          "description": w.get("description") or "", "count": count.get(w["id"], 0),
                          "removable": bool(w.get("store"))})
        return found

    @Property("QVariantList", constant=True)
    def categories(self):
        return [{"value": value, "name": self.tr(name)} for value, name in widgetcatalog.CATEGORIES]

    @Property(bool, notify=selectionChanged)
    def sharesSource(self):
        """The selected widget has an older twin that decides its source (see SHARED_SOURCE)."""
        item = self._item(self._selected)
        return item is not None and item["template"] in store.SHARED_SOURCE and \
            next(i for i in self._draft if i["template"] == item["template"]) is not item

    @Property(str, notify=changed)
    def problem(self):
        """The first wrong setting of the draft, empty when it can be saved."""
        for item in self._draft:
            field = store.check_settings(item["settings"])
            if field:
                return self.tr("%1: %2 is not valid").replace("%1", self.tr(item["name"])).replace("%2", self.tr(field))
        return ""

    # --- editing ---

    def _item(self, key):
        return next((i for i in self._draft if i["key"] == key), None)

    def _state(self):
        return copy.deepcopy((self._draft, self._pages, self._grid))

    def _edited(self, tag=None):
        """After every change of the draft. tag: changes with the same tag right after each other are one step."""
        state = self._state()
        if self._last is not None and state != self._last:
            now = time.monotonic()
            if tag is None or tag != self._last_tag or now - self._last_at > SAME_EDIT_SECONDS:
                self._undo = (self._undo + [self._last])[-UNDO_STEPS:]
            self._redo = []
            self._last_tag, self._last_at = tag, now
        self._last = state
        self._show()

    def _go(self, state):
        self._draft, self._pages, self._grid = copy.deepcopy(state)
        self._last, self._last_tag = state, None
        self._page = min(self._page, len(self._pages) - 1)
        if self._item(self._selected) is None:
            self._selected = ""
        self._show()

    @Slot()
    def undo(self):
        if self._undo:
            self._redo.append(self._last)
            self._go(self._undo.pop())

    @Slot()
    def redo(self):
        if self._redo:
            self._undo.append(self._last)
            self._go(self._redo.pop())

    def _show(self):
        self.edge.set_preview_items([i for i in self._draft if not i["hidden"]])
        self.changed.emit()
        self.selectionChanged.emit()

    # --- pages ---

    @Slot(int)
    def showPage(self, page):
        page = max(0, min(len(self._pages) - 1, int(page)))
        if page != self._page:
            self._page = page
            item = self._item(self._selected)
            if item is not None and item["page"] != page:
                self._selected = ""
            self.changed.emit()
            self.selectionChanged.emit()

    @Slot()
    def addPage(self):
        if len(self._pages) >= store.MAX_PAGES:
            self.backend.notify.emit(self.tr("There can't be more pages"), False)
            return
        self._pages.append(store.new_page(self.tr("Page %1").replace("%1", str(len(self._pages) + 1))))
        self._page, self._selected = len(self._pages) - 1, ""
        self._edited()

    @Slot(int)
    def removePage(self, page):
        """Removes a page with its widgets; undo brings them back."""
        if len(self._pages) < 2 or not 0 <= page < len(self._pages):
            return
        del self._pages[page]
        self._draft = [i for i in self._draft if i["page"] != page]
        for item in self._draft:
            if item["page"] > page:
                item["page"] -= 1
        self._page = min(self._page if self._page < page else self._page - 1, len(self._pages) - 1)
        self._page = max(0, self._page)
        self._selected = ""
        self._edited()

    @Slot(int, str, str)
    def setPageField(self, page, name, value):
        if not 0 <= page < len(self._pages) or name not in ("name", "when", "from", "to"):
            return
        if name in ("from", "to") and not store.TIME.match(value) or name == "when" and value not in store.PAGE_WHEN:
            return
        self._pages[page] = dict(self._pages[page], **{name: value[:40]})
        self._edited(("page", page, name))

    @Slot(str, int)
    def moveToPage(self, key, page):
        item = self._item(key)
        if item is None or not 0 <= page < len(self._pages) or item["page"] == page:
            return
        if not item["hidden"] and not store.fits(dict(item, page=page), self._draft, self._grid):
            spot = store.free_spot(self._draft, item["w"], item["h"], self._grid, page)
            if spot is None:
                self.backend.notify.emit(self.tr("There is no free place for this widget"), False)
                return
            item.update(x=spot["x"], y=spot["y"], w=spot["w"], h=spot["h"])
        item["page"] = page
        self._page = page
        self._edited()

    @Slot(int, int)
    def fitGrid(self, columns, rows):
        """Another number of cells, for another screen; widgets that don't fit move, also to a new page."""
        low, high = store.GRID_LIMITS
        if low <= columns <= high and low <= rows <= high and (columns, rows) != self._grid:
            self._take(store.reflow(self._layout(), columns, rows))
            self._edited()

    @Slot(str)
    def select(self, key):
        if key != self._selected:
            self._selected = key
            item = self._item(key)
            if item is not None and item["page"] != self._page:
                self._page = item["page"]
                self.changed.emit()
            self.selectionChanged.emit()
            self.refreshChoices()

    @Slot(str, int, int, int, int, result=bool)
    def place(self, key, x, y, w, h):
        """Moves or resizes a widget; refused when it would leave the grid or cover another widget."""
        item = self._item(key)
        if item is None:
            return False
        candidate = dict(item, x=int(x), y=int(y), w=int(w), h=int(h))
        if not store.fits(candidate, self._draft, self._grid):
            self.changed.emit()      # puts the dragged frame back
            return False
        item.update(x=candidate["x"], y=candidate["y"], w=candidate["w"], h=candidate["h"])
        self._edited()
        return True

    @Slot(str, bool)
    def setHidden(self, key, hidden):
        item = self._item(key)
        if item is None:
            return
        if not hidden and not store.fits(dict(item, hidden=False), self._draft, self._grid):
            spot = store.free_spot(self._draft, item["w"], item["h"], self._grid, item["page"])
            if spot is None:
                self.backend.notify.emit(self.tr("There is no free place for this widget"), False)
                return
            item.update(x=spot["x"], y=spot["y"], w=spot["w"], h=spot["h"])
        item["hidden"] = bool(hidden)
        self._edited()

    @Slot(int)
    def add(self, widget_id):
        """Adds a widget to the page of the editor, also when the layout already has one of this kind."""
        self._add(widget_id, widget_settings(widget_id) if widget_id in WIDGET_DEFAULTS else None)

    @Slot(str)
    def duplicate(self, key):
        item = self._item(key)
        if item is not None and not item["custom"]:
            self._add(item["widgetId"], copy.deepcopy(item["settings"]), item["w"], item["h"])

    def _place_for(self, w, h):
        """A free spot on the page of the editor. When it is full: hidden, to show once there is room."""
        spot = store.free_spot(self._draft, w, h, self._grid, self._page)
        if spot is not None:
            return spot, False
        self.backend.notify.emit(self.tr("No free place: the widget is added hidden. Make room and turn it on."), False)
        return {"x": 0, "y": 0, "w": min(w, self._grid[0]), "h": min(h, self._grid[1])}, True

    def _add(self, widget_id, settings, w=4, h=4):
        number = store.free_copy(widget_id, self._draft)
        if settings is None or number is None:
            return
        spot, hidden = self._place_for(w, h)
        item = {"widgetId": widget_id, "x": spot["x"], "y": spot["y"], "w": spot["w"], "h": spot["h"],
                "hidden": hidden, "settings": settings, "copy": number, "page": self._page, "custom": "",
                "template": settings["template"], "name": WIDGET_NAMES[widget_id]}
        item["key"] = store.item_key(item)
        self._draft.append(item)
        self._selected = item["key"]
        self._edited()
        self.refreshChoices()

    @Slot(str)
    def addCustom(self, widget_id):
        """Adds an own widget in its default size; its settings show right away."""
        widget = self.custom_widgets.manifest(widget_id) if self.custom_widgets else None
        if widget is None or self._item("custom:" + widget_id):
            return
        spot, hidden = self._place_for(widget["size"]["w"], widget["size"]["h"])
        item = store.custom_item(widget_id, spot["x"], spot["y"], spot["w"], spot["h"], hidden)
        item.update(key="custom:" + widget_id, template="custom", name=widget["name"], page=self._page, copy=1)
        self._draft.append(item)
        self._selected = item["key"]
        self._edited()

    @Slot(str)
    def remove(self, key):
        self._draft = [i for i in self._draft if i["key"] != key]
        if self._selected == key:
            self._selected = ""
        self._edited()

    @Slot(str, str, "QVariant")
    def setSetting(self, key, name, value):
        item = self._item(key)
        if item is None:
            return
        field = next((f for f in store.fields(item["template"]) if f["name"] == name), None)
        if field and field["kind"] == "int":
            try:
                value = int(value)
            except (TypeError, ValueError):
                pass
        elif field and field["kind"] == "float":
            try:
                value = float(value)
            except (TypeError, ValueError):
                pass
        elif field and field["kind"] == "channel":
            value = int(value or 0)
        item["settings"] = dict(item["settings"], **{name: value})
        self._edited((key, name))

    @Slot()
    def save(self):
        problem = self.problem
        if problem:
            self.backend.notify.emit(problem, False)
            return
        self._use(self._layout())
        self.backend.notify.emit(self.tr("Layout saved"), True)

    @Slot()
    def revert(self):
        """Back to the saved layout; also this can be undone."""
        self._take(self._saved)
        self._edited()

    # --- files ---

    @Slot(result="QVariantList")
    def backups(self):
        return files.backups(self.path)

    @Slot(str)
    def restoreBackup(self, name):
        layout = files.load_backup(self.path, name)
        if layout is None:
            self.backend.notify.emit(self.tr("This backup can't be read"), False)
            return
        self._take(layout)
        self._edited()

    @Slot(QUrl, bool)
    def exportLayout(self, url, share):
        """share: only places, colours, numbers and choices, without texts, addresses and passwords."""
        try:
            files.export(store.clean(self._layout()), url.toLocalFile(), share)
        except OSError as error:
            self.backend.notify.emit(str(error), False)
            return
        self.backend.notify.emit(self.tr("Layout exported"), True)

    @Slot(QUrl, result=str)
    def readImport(self, url):
        """Reads a layout file: "bad", "looks" (nothing personal in it) or "personal" (ask whose it is)."""
        self._import = files.read_file(url.toLocalFile())
        if self._import is None:
            return "bad"
        return "personal" if files.personal(self._import) else "looks"

    @Slot(bool)
    def finishImport(self, everything):
        if self._import is None:
            return
        self._take(self._import if everything else files.looks_only(self._import))
        self._import = None
        self._selected = ""
        self._edited()

    @Slot()
    def resetDefaults(self):
        """A draft with the upstream default widgets; saved only with save()."""
        self._take(store.default_layout())
        self._selected = ""
        self._edited()

    @Slot()
    def importFromOpenLinkHub(self, only_if_new=False):
        """Takes over the fork's layout and OpenLinkHub's widget settings."""
        def done(ok, data, error):
            payload = (data or {}).get("data") if ok else None
            if not payload:
                if not only_if_new:
                    self.backend.notify.emit(self.tr("OpenLinkHub has no XENEON EDGE layout"), False)
                return
            serial = payload.get("serial") or ""
            self.backend.api.get("/api/devices/" + serial, lambda ok2, d2, e2: finish(
                payload, ((d2 or {}).get("device") or {}).get("DeviceProfile", {}).get("WidgetAreas") if ok2 else None))

        def finish(payload, profile_areas):
            # Only the first time when the user hasn't saved anything meanwhile
            if only_if_new and self._file_time() is not None:
                return
            layout = store.from_openlinkhub(payload.get("areas") or [], payload.get("layout"), profile_areas)
            if only_if_new:
                self._use(layout)
            else:
                self._take(layout)
                self._edited()
            self.backend.notify.emit(self.tr("Layout taken over from OpenLinkHub"), True)
        self.backend.api.get("/api/xeneonLayout", done)

    # --- choices for the settings ---

    @Property(int, notify=choicesChanged)
    def choicesVersion(self):
        return self._choices_version

    def _choices_arrived(self):
        self._choices_version += 1
        self.choicesChanged.emit()

    @Slot()
    def refreshChoices(self):
        """Devices and sensors for the settings form (still from OpenLinkHub)."""
        def stats(ok, data, error):
            self._stats = real_temperatures((data or {}).get("data") or {}) if ok else {}
            self._choices_arrived()

        def tray(ok, data, error):
            self._battery = ((data or {}).get("data") or {}).get("battery") or {} if ok else {}
            self._choices_arrived()
        def temperatures(ok, data, error):
            profiles = (data or {}).get("data") if ok else None
            self._fan_profiles = sorted(k for k, v in profiles.items() if not v.get("Hidden")) \
                if isinstance(profiles, dict) else []
            self._choices_arrived()
        self._audio_found = desktop.Audio().read(inputs=True, streams=True) or {}
        self.backend.api.get("/api/stats/devices", stats)
        self.backend.api.get("/api/systray", tray)
        self.backend.api.get("/api/temperatures/", temperatures)

    @staticmethod
    def _media_players():
        reply = QDBusConnection.sessionBus().interface().registeredServiceNames()
        return [n for n in (reply.value() if reply.isValid() else []) if n.startswith(media.MPRIS_PREFIX)]

    @Slot(str, str, result="QVariantList")
    def choices(self, kind, device=""):
        products = {d["serial"]: d["product"] for d in self.backend.devices}
        if kind == "device":
            return [{"value": "", "name": self.tr("(none)")}] + [
                {"value": serial, "name": products.get(serial, serial)} for serial in sorted(self._stats)]
        if kind == "profileDevice":
            return [{"value": "", "name": self.tr("(none)")}] + [
                {"value": d["serial"], "name": d["product"]} for d in self.backend.devices]
        if kind == "channel":
            channels = ((self._stats.get(device) or {}).get("Devices") or {})
            return [{"value": int(c), "name": "%s · %s" % (c, v.get("Label") if v.get("Label") not in (None, "", "Set Label")
                                                          else v.get("Device") or "")}
                    for c, v in sorted(channels.items(), key=lambda kv: int(kv[0]))]
        if kind == "battery":
            others = sorted(other_batteries()[0].items())
            return [{"value": "", "name": self.tr("All devices")}] + [
                {"value": serial, "name": b.get("Device") or serial} for serial, b in sorted(self._battery.items()) + others]
        if kind == "disks":
            models = system.disk_models()
            return [{"value": n, "name": "%s (%s)" % (models.get(n) or n, n)} for n in system.whole_disks()]
        if kind == "batteries":
            return self.choices("battery", device)[1:]
        if kind == "mount":
            return [{"value": "", "name": self.tr("All file systems")}] + [
                {"value": m["MountPoint"], "name": m["MountPoint"]} for m in sensors.storage_mounts()]
        if kind == "mounts":
            return [{"value": m["MountPoint"], "name": m["MountPoint"]} for m in sensors.storage_mounts()]
        if kind == "netInterface":
            return [{"value": "", "name": self.tr("All connections")}] + [
                {"value": name, "name": name} for name in sorted(sensors.network_counters())]
        if kind == "psuDevice":
            return [{"value": "", "name": self.tr("The first power supply")}] + [
                {"value": d["serial"], "name": d["product"]} for d in self.backend.devices if d.get("page") == "psu"]
        if kind == "fanProfile":
            return [{"value": name, "name": name} for name in self._fan_profiles]
        if kind == "fanProfileOptional":
            return [{"value": "", "name": self.tr("Don't change")}] + self.choices("fanProfile", device)
        if kind in ("audioOutputs", "audioInputs", "audioInput"):
            found = getattr(self, "_audio_found", {}).get("inputs" if kind != "audioOutputs" else "outputs") or []
            rows = [{"value": d["name"], "name": d["description"]} for d in found]
            return ([{"value": "", "name": self.tr("The default microphone")}] + rows) if kind == "audioInput" else rows
        if kind == "mediaPlayer":
            running = {media.short_name(n) for n in self._media_players()}
            known = sorted(running | {"spotify", "firefox", "chromium", "vlc", "elisa"}, key=str.lower)
            return [{"value": "", "name": self.tr("The one that plays")}] + [
                {"value": n, "name": n + ("" if n in running else " " + self.tr("(not running)"))} for n in known]
        if kind == "audioApps":
            apps = sorted({st["app"] for st in getattr(self, "_audio_found", {}).get("streams") or []}, key=str.lower)
            return [{"value": a, "name": a} for a in apps]
        if kind == "storageSensor":
            return [{"value": "", "name": self.tr("Don't show")}, {"value": "*", "name": self.tr("All drives")}] + [
                {"value": t["Key"], "name": "%s (%s)" % (t["Model"], t["Key"])} for t in sensors.storage_temperatures()]
        return []

    @Slot(str, result="QVariantList")
    def fields(self, template):
        out = []
        for field in store.fields(template):
            f = dict(field, label=self.tr(field["label"]))
            if "choices" in f:
                f["choices"] = [dict(c, name=self.tr(c["name"])) for c in f["choices"]]
            out.append(f)
        return out

    # --- weather city ---

    @Slot(str)
    def searchCity(self, name):
        """Looks a city up with Open-Meteo's geocoding; only when the user asks for it."""
        name = name.strip()
        if len(name) < 2:
            return
        url = QUrl(self.geocoding_url)
        query = QUrlQuery()
        for k, v in (("name", name), ("count", "6"), ("format", "json")):
            query.addQueryItem(k, v)
        url.setQuery(query)
        reply = self.backend.api.manager.get(QNetworkRequest(url))
        reply.finished.connect(lambda: self._cities(reply))

    def _cities(self, reply):
        raw = bytes(reply.readAll())
        reply.deleteLater()
        try:
            results = json.loads(raw).get("results") or []
        except (ValueError, AttributeError):
            results = []
        self.citiesFound.emit([{"name": r.get("name") or "", "country": r.get("country") or "",
                                "admin": r.get("admin1") or "", "latitude": r.get("latitude"),
                                "longitude": r.get("longitude")} for r in results])

    @Slot(str, "QVariantMap")
    def setCity(self, key, city):
        item = self._item(key)
        if item is None:
            return
        item["settings"] = dict(item["settings"], city=city.get("name", ""), country=city.get("country", ""),
                                latitude=float(city.get("latitude") or 0), longitude=float(city.get("longitude") or 0))
        self._edited()
