# What the XENEON EDGE widgets 79-83 read and do
# Author: wwoutt (2026-12-24), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Window switcher (79), virtual desktops (80), volume per audio device (81), volume per
# program (82) and the audio output switcher (83).
#
# Windows and desktops: KDE's KWin (Wayland and X11) through a small KWin script that sends
# the window list back over D-Bus, and wmctrl on other X11 desktops. Audio: pactl, which
# PipeWire (pipewire-pulse) and PulseAudio both have, with its JSON output.

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PySide6.QtCore import ClassInfo, QObject, Signal, Slot

SERVICE = "org.quartercore.Kiosk"
SCRIPT_NAME = "quartercore-windows"


def _run(args, timeout=5):
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL,
                                env=dict(os.environ, LC_ALL="C"))
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout if result.returncode == 0 else None


# --- windows (79) ---

LIST_SCRIPT = """
var out = [];
var list = workspace.windowList ? workspace.windowList() : workspace.clientList();
var active = workspace.activeWindow || workspace.activeClient;
for (var i = 0; i < list.length; i++) {
    var w = list[i];
    if (!w.normalWindow || w.skipTaskbar) continue;
    out.push({id: String(w.internalId), title: String(w.caption), app: String(w.resourceClass),
              icon: String(w.desktopFileName || w.resourceClass || ""), minimized: !!w.minimized, active: w === active});
}
callDBus("%(service)s", "/windows", "org.quartercore.Windows", "update", JSON.stringify(out));
"""

ACTIVATE_SCRIPT = """
var list = workspace.windowList ? workspace.windowList() : workspace.clientList();
var active = workspace.activeWindow || workspace.activeClient;
for (var i = 0; i < list.length; i++) {
    var w = list[i];
    if (String(w.internalId) !== "%(id)s") continue;
    if (w === active && %(toggle)s) { w.minimized = true; }
    else { w.minimized = false; if (workspace.activeWindow !== undefined) workspace.activeWindow = w; else workspace.activeClient = w; }
}
"""

SAFE_ID = re.compile(r"[{}0-9a-fA-Fx-]{1,64}")


@ClassInfo({"D-Bus Interface": "org.quartercore.Windows"})
class _Receiver(QObject):
    """Gets the window list from the KWin script."""

    def __init__(self, owner):
        super().__init__()
        self.owner = owner

    @Slot(str)
    def update(self, text):
        self.owner._got(text)


class Windows(QObject):
    """Open windows as {id, title, app, icon, minimized, active}; changed() when a new list is in."""

    changed = Signal()

    def __init__(self, own_app="quartercore", parent=None, connect=True):
        super().__init__(parent)
        self.own_app = own_app
        self.windows = None
        self.kind = None
        self.folder = Path(tempfile.mkdtemp(prefix="quartercore-kwin-"))
        self._receiver = None
        try:
            from PySide6.QtDBus import QDBusConnection, QDBusInterface
        except ImportError:
            QDBusConnection = None
        if QDBusConnection is not None and connect:
            self.bus = QDBusConnection.sessionBus()
            scripting = QDBusInterface("org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting", self.bus)
            if scripting.isValid() and self.bus.registerService(SERVICE):
                self._receiver = _Receiver(self)
                if self.bus.registerObject("/windows", self._receiver,
                                           QDBusConnection.RegisterOption.ExportAllSlots):
                    self.scripting = scripting
                    self.kind = "kwin"
        if connect and self.kind is None and os.environ.get("XDG_SESSION_TYPE") == "x11" and shutil.which("wmctrl"):
            self.kind = "wmctrl"

    def _script(self, name, text):
        """Loads and runs a KWin script; the one before with that name goes first."""
        from PySide6.QtDBus import QDBusInterface
        path = self.folder / (name + ".js")
        path.write_text(text)
        self.scripting.call("unloadScript", name)
        reply = self.scripting.call("loadScript", str(path), name)
        found = reply.arguments() if reply else []
        if not found or not isinstance(found[0], int) or found[0] < 0:
            return False
        script = QDBusInterface("org.kde.KWin", "/Scripting/Script%d" % found[0], "org.kde.kwin.Script", self.bus)
        script.call("run")
        return True

    def refresh(self):
        if self.kind == "kwin":
            self._script(SCRIPT_NAME, LIST_SCRIPT % {"service": SERVICE})
        elif self.kind == "wmctrl":
            self.windows = parse_wmctrl(_run(["wmctrl", "-lx"]) or "", _run(["xprop", "-root", "_NET_ACTIVE_WINDOW"]))
            self.changed.emit()

    def _got(self, text):
        if self.kind == "kwin":
            self.scripting.call("unloadScript", SCRIPT_NAME)      # it has done its work: leave nothing behind
        try:
            found = json.loads(text)
        except ValueError:
            return
        self.windows = [w for w in found if isinstance(w, dict) and str(w.get("app", "")).lower() != self.own_app]
        self.changed.emit()

    def activate(self, window_id, toggle=True):
        if not SAFE_ID.fullmatch(str(window_id)):
            return False
        if self.kind == "kwin":
            ok = self._script(SCRIPT_NAME + "-activate", ACTIVATE_SCRIPT % {"id": window_id,
                                                                            "toggle": "true" if toggle else "false"})
            self.refresh()
            return ok
        if self.kind == "wmctrl":
            return _run(["wmctrl", "-ia", window_id]) is not None
        return False

    def close(self):
        if self.kind == "kwin":
            self.scripting.call("unloadScript", SCRIPT_NAME)
            self.scripting.call("unloadScript", SCRIPT_NAME + "-activate")


def parse_wmctrl(text, active_line=None):
    """`wmctrl -lx` lines: id, desktop, class (instance.Class), host, title."""
    active = None
    if active_line:
        found = re.search(r"0x[0-9a-fA-F]+", active_line)
        active = int(found.group(0), 16) if found else None
    windows = []
    for line in text.splitlines():
        parts = line.split(None, 4)
        if len(parts) < 4 or parts[1] == "-1":       # -1: sticky panels and docks
            continue
        app = parts[2].split(".")[-1]
        windows.append({"id": parts[0], "title": parts[4] if len(parts) > 4 else app, "app": app,
                        "icon": app.lower(), "minimized": False, "active": int(parts[0], 16) == active})
    return windows


def windows_view(windows, kind, count=12, hide=()):
    """hide: programs (lower case, the app name or its window title) to leave out."""
    if kind is None:
        return {"available": False, "reason": "noWindowManager"}
    if windows is None:
        return {"available": False, "reason": "loading"}
    windows = [w for w in windows if str(w.get("app") or "").lower() not in hide
               and str(w.get("title") or "").lower() not in hide]
    return {"available": True, "windows": [{"id": w["id"], "title": w.get("title") or w.get("app") or "?",
                                            "app": w.get("app") or "", "icon": w.get("icon") or "",
                                            "minimized": bool(w.get("minimized")), "active": bool(w.get("active"))}
                                           for w in windows[:count]]}


# --- virtual desktops (80) ---

class Desktops:
    """KWin's virtual desktops over D-Bus (busctl), or wmctrl on other X11 desktops."""

    PATH = ("org.kde.KWin", "/VirtualDesktopManager", "org.kde.KWin.VirtualDesktopManager")

    def __init__(self, run=_run, which=shutil.which, env=os.environ):
        self.run, self.which = run, which
        self.kind = "kwin" if which("busctl") else None
        self.x11 = env.get("XDG_SESSION_TYPE") == "x11" and which("wmctrl")

    def read(self):
        if self.kind == "kwin":
            desktops = self.run(["busctl", "--user", "--json=short", "get-property", *self.PATH, "desktops"])
            current = self.run(["busctl", "--user", "--json=short", "get-property", *self.PATH, "current"])
            if desktops and current:
                try:
                    rows = json.loads(desktops)["data"]
                    now = json.loads(current)["data"]
                    return {"kind": "kwin", "desktops": [{"id": d[1], "name": d[2], "current": d[1] == now}
                                                         for d in sorted(rows, key=lambda d: d[0])]}
                except (ValueError, KeyError, IndexError, TypeError):
                    pass
        if self.x11:
            text = self.run(["wmctrl", "-d"])
            if text is not None:
                return {"kind": "wmctrl", "desktops": parse_wmctrl_desktops(text)}
        return None

    def switch(self, desktop_id):
        desktop_id = str(desktop_id)
        if self.kind == "kwin" and re.fullmatch(r"[0-9a-fA-F-]{1,64}", desktop_id):
            if self.run(["busctl", "--user", "set-property", *self.PATH, "current", "s", desktop_id]) is not None:
                return True
        if self.x11 and desktop_id.isdigit():
            return self.run(["wmctrl", "-s", desktop_id]) is not None
        return False


def parse_wmctrl_desktops(text):
    rows = []
    for line in text.splitlines():
        parts = line.split(None, 9)
        if len(parts) >= 2:
            rows.append({"id": parts[0], "name": parts[-1] if len(parts) == 10 else "Desktop %d" % (int(parts[0]) + 1),
                         "current": parts[1] == "*"})
    return rows


def desktops_view(found, names=""):
    """names: own names by position, "Work, Games, Music" (an empty one keeps the desktop's name)."""
    if found is None:
        return {"available": False}
    own = [n.strip() for n in str(names or "").split(",")]
    return {"available": True, "desktops": [dict(d, name=own[i] if i < len(own) and own[i] else d["name"])
                                            for i, d in enumerate(found["desktops"])]}


# --- audio (81, 82, 83) ---

def _percent(volume):
    """Mean of the channels of a pactl volume, in percent."""
    values = []
    for channel in (volume or {}).values():
        found = re.match(r"(\d+)%", str((channel or {}).get("value_percent", "")))
        if found:
            values.append(int(found.group(1)))
    return round(sum(values) / len(values)) if values else 0


class Audio:
    """Devices and streams of PipeWire or PulseAudio through pactl."""

    def __init__(self, run=_run, which=shutil.which):
        self.run = run
        self.present = bool(which("pactl"))

    def _list(self, what):
        text = self.run(["pactl", "-f", "json", "list", what])
        try:
            return json.loads(text) if text else None
        except ValueError:
            return None

    def read(self, inputs=False, streams=False):
        if not self.present:
            return None
        sinks = self._list("sinks")
        if sinks is None:
            return None
        default_sink = (self.run(["pactl", "get-default-sink"]) or "").strip()
        found = {"outputs": [device(s, default_sink) for s in sinks]}
        if inputs:
            default_source = (self.run(["pactl", "get-default-source"]) or "").strip()
            found["inputs"] = [device(s, default_source) for s in self._list("sources") or []
                               if not str(s.get("name", "")).endswith(".monitor")]
        if streams:
            found["streams"] = [stream(s) for s in self._list("sink-inputs") or []]
        return found

    def set_volume(self, kind, name, percent):
        percent = max(0, min(150, int(percent)))
        command = {"output": "set-sink-volume", "input": "set-source-volume", "stream": "set-sink-input-volume"}.get(kind)
        if not command or not re.fullmatch(r"[\w.:@-]{1,200}", str(name)):
            return False
        return self.run(["pactl", command, str(name), "%d%%" % percent]) is not None

    def toggle_mute(self, kind, name):
        command = {"output": "set-sink-mute", "input": "set-source-mute", "stream": "set-sink-input-mute"}.get(kind)
        if not command or not re.fullmatch(r"[\w.:@-]{1,200}", str(name)):
            return False
        return self.run(["pactl", command, str(name), "toggle"]) is not None

    def set_default(self, name):
        if not re.fullmatch(r"[\w.:@-]{1,200}", str(name)):
            return False
        return self.run(["pactl", "set-default-sink", str(name)]) is not None


def device(entry, default):
    properties = entry.get("properties") or {}
    name = entry.get("name") or ""
    return {"name": name, "description": entry.get("description") or properties.get("device.description") or name,
            "volume": _percent(entry.get("volume")), "mute": bool(entry.get("mute")), "default": name == default,
            "icon": properties.get("device.icon_name") or "", "bus": properties.get("device.bus") or "",
            "headset": bool(re.search(r"headset|headphone|hands-free", (
                properties.get("device.form_factor", "") + " " + str(entry.get("active_port") or "") + " " +
                (entry.get("description") or "")), re.I))}


def stream(entry):
    properties = entry.get("properties") or {}
    return {"name": str(entry.get("index")), "sink": entry.get("sink"),
            "app": properties.get("application.name") or properties.get("node.name") or "?",
            "title": properties.get("media.name") or "", "icon": properties.get("application.icon_name") or "",
            "volume": _percent(entry.get("volume")), "mute": bool(entry.get("mute")), "corked": bool(entry.get("corked"))}


def name_set(text):
    """Names typed in a setting, separated by commas or new lines, in lower case."""
    return {n.strip().lower() for n in re.split(r"[,\n]+", str(text or "")) if n.strip()}


def parse_pick(text):
    """A pick setting: one "name=Own name" (or just "name") per line, in {name: own name or ""}."""
    out = {}
    for line in str(text or "").splitlines():
        name, _, label = line.partition("=")
        if name.strip():
            out[name.strip()] = label.strip()
    return out


def picked(rows, text):
    """The rows a pick setting names, with their own names; all rows when it names none."""
    chosen = parse_pick(text)
    if not chosen:
        return rows
    return [dict(r, description=chosen[r["name"]] or r["description"]) for r in rows if r["name"] in chosen]


def devices_view(found, show_inputs=False, outputs="", inputs=""):
    if found is None:
        return {"available": False}
    rows = [dict(d, kind="output") for d in picked(found["outputs"], outputs)]
    if show_inputs:
        rows += [dict(d, kind="input") for d in picked(found.get("inputs") or [], inputs)]
    return {"available": True, "devices": rows}


def streams_view(found, hide=""):
    if found is None:
        return {"available": False}
    hidden = {n.lower() for n in parse_pick(hide)}
    return {"available": True, "streams": [s for s in found.get("streams") or [] if s["app"].lower() not in hidden]}


def outputs_view(found, outputs=""):
    if found is None:
        return {"available": False}
    return {"available": True, "outputs": picked(found["outputs"], outputs)}
