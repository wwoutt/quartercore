# What the XENEON EDGE widgets 44-48 read and show; none of them needs OpenLinkHub
# Author: wwoutt (2026-12-23), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Pending updates (44), containers (45), board temperatures (46), voltages (47) and
# errors in the system log (48). Every reader returns None when this computer doesn't
# have the source, so the widget can say so.

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from .sensors import HWMON, hwmon_chips


def _run(args, timeout=60):
    """(exit code, output); (None, "") when the program can't run."""
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=timeout,
                                env=dict(os.environ, LC_ALL="C"), stdin=subprocess.DEVNULL)
        return result.returncode, result.stdout
    except (OSError, subprocess.SubprocessError):
        return None, ""


# --- pending updates (44) ---

def count_lines(text, skip=()):
    return sum(1 for line in text.splitlines() if line.strip() and not line.startswith(skip))


class Updates:
    """Pending updates of the system and of Flatpak, from whichever package manager this computer has.

    Asks the package managers themselves, so it uses the network; the kiosk does it once an hour."""

    def __init__(self, run=_run, which=shutil.which, ostree=lambda: os.path.exists("/run/ostree-booted")):
        self.run, self.which, self.ostree = run, which, ostree

    def system(self):
        """(manager, count) or None; count None when the check failed."""
        if self.ostree() and self.which("rpm-ostree"):
            code, out = self.run(["rpm-ostree", "upgrade", "--check", "--unchanged-exit-77"])
            if code not in (0, 77):
                return "rpm-ostree", None
            # rpm-ostree tells one new image, not a number of packages
            return "rpm-ostree", 0 if code == 77 or "No updates available" in out else 1
        if self.which("dnf"):
            code, out = self.run(["dnf", "-q", "check-update"])
            if code == 100:
                return "dnf", count_lines(out, skip=("Obsoleting", " ", "Last metadata", "Security:"))
            return "dnf", 0 if code == 0 else None
        if self.which("apt"):
            code, out = self.run(["apt", "list", "--upgradable"])
            return "apt", count_lines(out, skip=("Listing", "WARNING")) if code == 0 else None
        if self.which("checkupdates"):
            code, out = self.run(["checkupdates"])
            return "pacman", count_lines(out) if code in (0, 2) else None   # 2: nothing to update
        if self.which("zypper"):
            code, out = self.run(["zypper", "-q", "lu"])
            return "zypper", sum(1 for line in out.splitlines() if line.startswith("v ")) if code == 0 else None
        return None

    def flatpak(self):
        if not self.which("flatpak"):
            return None
        code, out = self.run(["flatpak", "remote-ls", "--updates", "--columns=application"])
        return count_lines(out) if code == 0 else None

    def read(self):
        system, flatpak = self.system(), self.flatpak()
        if system is None and flatpak is None:
            return None
        return {"system": system, "flatpak": flatpak}


def updates_view(found):
    if found is None:
        return {"available": False}
    rows = []
    if found["system"] is not None:
        manager, count = found["system"]
        rows.append({"name": manager, "count": count, "image": manager == "rpm-ostree"})
    if found["flatpak"] is not None:
        rows.append({"name": "Flatpak", "count": found["flatpak"], "image": False})
    pending = sum(r["count"] or 0 for r in rows)
    return {"available": True, "rows": rows, "pending": pending,
            "failed": any(r["count"] is None for r in rows)}


# --- containers (45) ---

class Containers:
    """The user's podman containers (docker when there is no podman)."""

    def __init__(self, run=_run, which=shutil.which):
        self.run = run
        self.tool = "podman" if which("podman") else "docker" if which("docker") else ""

    def read(self):
        if not self.tool:
            return None
        code, out = self.run([self.tool, "ps", "-a", "--format", "json"] if self.tool == "podman"
                             else ["docker", "ps", "-a", "--format", "{{json .}}"], timeout=15)
        if code != 0:
            return None
        try:
            rows = json.loads(out) if self.tool == "podman" else [json.loads(line) for line in out.splitlines() if line]
        except ValueError:
            return None
        found = []
        for c in rows or []:
            names = c.get("Names") or c.get("Name") or ""
            name = names[0] if isinstance(names, list) and names else str(names)
            state = str(c.get("State") or "").lower()
            found.append({"name": name, "image": str(c.get("Image") or "").rsplit("/", 1)[-1],
                          "state": state, "status": c.get("Status") or state})
        return {"tool": self.tool, "containers": found}


def containers_view(found, running_only=False):
    if found is None:
        return {"available": False}
    rows = sorted(found["containers"], key=lambda c: (c["state"] != "running", c["name"].lower()))
    running = sum(1 for c in rows if c["state"] == "running")
    count = len(rows)
    if running_only:
        rows = [c for c in rows if c["state"] == "running"]
    return {"available": True, "tool": found["tool"],
            "running": running, "count": count,
            "containers": [dict(c, level="ok" if c["state"] == "running" else
                                "fail" if c["state"] in ("exited", "dead") and "(0)" not in c["status"] else "off")
                           for c in rows]}


# --- board temperatures (46) and voltages (47), from hwmon (what lm-sensors shows) ---

# Chips that other widgets show already, or that aren't on the motherboard
NOT_BOARD = ("coretemp", "k10temp", "zenpower", "amdgpu", "nouveau", "nvme", "drivetemp", "corsairpsu",
             "iwlwifi", "r8169", "mt79", "ath1", "rtw", "BAT", "AC", "ucsi", "hidpp", "nzxt", "corsair")
CHIP_NAMES = {"gigabyte_wmi": "Board", "acpitz": "ACPI", "spd5118": "RAM", "jc42": "RAM", "asus_wmi_sensors": "Board",
              "asusec": "Board", "dell_smm": "Board", "thinkpad": "Board", "pch_": "Chipset"}


def chip_title(name):
    for key, title in CHIP_NAMES.items():
        if name.startswith(key):
            return title
    return name


def _value(folder, item):
    try:
        return int((folder / (item + "_input")).read_text().strip())
    except (OSError, ValueError):
        return None


def _label(folder, item):
    try:
        return (folder / (item + "_label")).read_text().strip()
    except OSError:
        return ""


def _items(folder, kind):
    try:
        names = os.listdir(folder)
    except OSError:
        return []
    found = {m.group(1) for m in (re.match(r"(%s\d+)_input$" % kind, n) for n in names) if m}
    return sorted(found, key=lambda n: int(n[len(kind):]))


def board_temperatures(root=HWMON):
    """[(name, °C)] of the motherboard, chipset, VRM and memory sensors; None without hwmon."""
    chips = hwmon_chips(root)
    if not chips:
        return None
    seen, rows = {}, []
    for name, folder in chips:
        if name.startswith(NOT_BOARD):
            continue
        title = chip_title(name)
        for item in _items(folder, "temp"):
            value = _value(folder, item)
            if value is None or not -40000 < value < 150000 or value == 0:
                continue        # unused inputs read 0 or nonsense
            label = _label(folder, item)
            if not label:
                seen[title] = seen.get(title, 0) + 1
                label = "%s %d" % (title, seen[title])
            elif title != name:
                label = "%s %s" % (title, label)
            rows.append((label, value / 1000))
    return rows


def voltages(root=HWMON):
    """[(chip title, name, volts)] of every voltage input; None without hwmon."""
    chips = hwmon_chips(root)
    if not chips:
        return None
    rows = []
    for name, folder in chips:
        for item in _items(folder, "in"):
            value = _value(folder, item)
            if value is None:
                continue
            rows.append((chip_title(name) if name != "corsairpsu" else "PSU", _label(folder, item) or item, value / 1000))
    return rows


def board_view(rows, settings, convert=lambda c, unit: c):
    if rows is None:
        return {"available": False, "reason": "noHwmon"}
    if not rows:
        return {"available": False, "reason": "noSensors"}
    unit = settings.get("unit") or "°C"
    try:
        warn = float(settings.get("warnAt") or 70)
    except (TypeError, ValueError):
        warn = 70.0
    return {"available": True, "unit": unit,
            "sensors": [{"name": n, "value": "%.0f" % convert(c, unit), "warn": c >= warn} for n, c in rows]}


def voltages_view(rows):
    if rows is None:
        return {"available": False, "reason": "noHwmon"}
    if not rows:
        return {"available": False, "reason": "noSensors"}
    return {"available": True,
            "voltages": [{"chip": chip, "name": name, "value": "%.3f V" % v if v < 2 else "%.2f V" % v}
                         for chip, name, v in rows]}


# --- system log errors (48) ---

class JournalErrors:
    """Messages of priority "err" and worse from the last hour (the ones this user may read)."""

    def __init__(self, run=_run, which=shutil.which):
        self.run = run
        self.present = bool(which("journalctl"))

    def read(self, hours=1):
        if not self.present:
            return None
        code, out = self.run(["journalctl", "-p", "err", "--since", "-%dh" % hours, "-o", "json", "-q",
                              "--no-pager", "-n", "500"], timeout=20)
        if code is None:
            return None
        found = []
        for line in out.splitlines():
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            message = entry.get("MESSAGE")
            if isinstance(message, list):      # binary messages come as a list of bytes
                message = bytes(b for b in message if isinstance(b, int)).decode("utf-8", "replace")
            found.append({"source": entry.get("SYSLOG_IDENTIFIER") or entry.get("_COMM") or "?",
                          "message": " ".join(str(message or "").split()),
                          "time": int(entry.get("__REALTIME_TIMESTAMP") or 0) // 1_000_000})
        return found


def journal_view(entries, hours=1, now=None, hide=()):
    """hide: program names (lower case) whose errors are left out."""
    if entries is None:
        return {"available": False}
    entries = [e for e in entries if e["source"].lower() not in hide]
    counts = {}
    for e in entries:
        counts[e["source"]] = counts.get(e["source"], 0) + 1
    newest = sorted(entries, key=lambda e: e["time"], reverse=True)[:8]
    return {"available": True, "count": len(entries), "hours": hours,
            "sources": [{"name": k, "count": v} for k, v in sorted(counts.items(), key=lambda kv: -kv[1])[:5]],
            "latest": [{"source": e["source"], "message": e["message"][:160]} for e in newest]}
