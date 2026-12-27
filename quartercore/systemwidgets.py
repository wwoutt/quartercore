# What the XENEON EDGE system widgets 39-43 read and show; none of them needs OpenLinkHub
# Author: wwoutt (2026-12-23), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# CPU power (39, RAPL), disk health (40, SMART through UDisks2), disk activity (41),
# swap and zram (42) and systemd services (43). Every reader returns None when this
# computer doesn't have the source, so the widget can say so.

import json
import os
import shutil
import subprocess
import time
from pathlib import Path

RAPL = Path("/sys/class/powercap")
SECTOR = 512    # /proc/diskstats counts 512-byte sectors, whatever the disk uses


def _read(path):
    try:
        return Path(path).read_text()
    except OSError:
        return None


def _run(args, timeout=3):
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=timeout,
                                env=dict(os.environ, LC_ALL="C"))
        return result.stdout
    except (OSError, subprocess.SubprocessError):
        return None


def _amount(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024 or unit == "TB":
            return ("%.0f %s" if unit in ("B", "KB") else "%.1f %s") % (n, unit)
        n /= 1024


# --- CPU power (39) ---

class CpuPower:
    """Watts of the CPU packages from the RAPL energy counters (Intel and AMD).

    read() gives {"domains": [(name, watts)], "total": watts}, {} on the first reading,
    "noAccess" when the counters are only readable by root (the default since 2020),
    or None when the computer has no RAPL."""

    def __init__(self, root=RAPL, clock=time.monotonic):
        self.root = Path(root)
        self.clock = clock
        self.previous = {}

    def zones(self):
        try:
            return sorted(p for p in self.root.glob("intel-rapl:*") if (p / "energy_uj").exists())
        except OSError:
            return []

    def read(self):
        zones = self.zones()
        if not zones:
            return None
        now = self.clock()
        domains, total, denied = [], 0.0, False
        for zone in zones:
            energy = _read(zone / "energy_uj")
            if energy is None:
                denied = True
                continue
            name = (_read(zone / "name") or zone.name).strip()
            top = int((_read(zone / "max_energy_range_uj") or "0").strip() or 0)
            before = self.previous.get(zone.name)
            self.previous[zone.name] = (int(energy), now)
            if not before or now <= before[1]:
                continue
            used = int(energy) - before[0]
            if used < 0 and top:
                used += top     # the counter wrapped around
            watts = used / 1e6 / (now - before[1])
            domains.append((name, watts))
            if zone.name.count(":") == 1:      # packages, not the core/uncore parts inside them
                total += watts
        if denied and not self.previous:
            return "noAccess"
        if not domains:
            return {}
        return {"domains": domains, "total": total}


def scaled(values):
    """Values 0-1 for MiniGraph, relative to the highest one."""
    top = max(values, default=0)
    return [v / top for v in values] if top > 0 else [0.0 for _ in values]


def cpu_power_view(reading, history):
    if reading is None:
        return {"available": False, "reason": "noRapl"}
    if reading == "noAccess":
        return {"available": False, "reason": "noAccess"}
    if not reading:
        return {"available": True, "watts": "…", "parts": [], "history": scaled(history)}
    names = {"package-0": "Package", "core": "Cores", "uncore": "Graphics", "dram": "Memory", "psys": "Platform"}
    return {"available": True, "watts": "%.0f W" % reading["total"], "history": scaled(history),
            "parts": [{"name": names.get(n, n), "watts": "%.1f W" % w} for n, w in reading["domains"]
                      if n != "package-0" and not n.startswith("package")]}


# --- disk health (40) ---

def _busctl(*args):
    text = _run(["busctl", "--system", "--json=short"] + list(args))
    try:
        return json.loads(text)["data"] if text else None
    except (ValueError, KeyError, TypeError):
        return None


def _unwrap(value):
    """busctl's {"type": ..., "data": ...} values to plain Python."""
    if isinstance(value, dict) and "data" in value and "type" in value:
        return _unwrap(value["data"])
    if isinstance(value, dict):
        return {k: _unwrap(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_unwrap(v) for v in value]
    return value


class UDisks:
    """SMART of every drive through UDisks2 on D-Bus: no root needed."""

    SERVICE = "org.freedesktop.UDisks2"

    def __init__(self, call=_busctl, tree=None, which=shutil.which):
        self.call = call
        self.tree = tree or (lambda: _run(["busctl", "--system", "tree", "--list", self.SERVICE]))
        self.present = bool(which("busctl"))

    def prop(self, path, interface, name):
        return _unwrap(self.call("get-property", self.SERVICE, path, interface, name))

    def drives(self):
        return [line.strip() for line in (self.tree() or "").splitlines() if "/drives/" in line]

    def read(self):
        """[drive dict] or None when UDisks2 isn't there."""
        if not self.present:
            return None
        paths = self.drives()
        if not paths:
            return None
        drives = []
        for path in paths:
            model = self.prop(path, self.SERVICE + ".Drive", "Model")
            if model is None:
                continue
            drive = {"model": model or path.rsplit("/", 1)[-1], "kind": ""}
            nvme = self.SERVICE + ".NVMe.Controller"
            ata = self.SERVICE + ".Drive.Ata"
            hours = self.prop(path, nvme, "SmartPowerOnHours")
            if hours is not None:
                attributes = _unwrap(self.call("call", self.SERVICE, path, nvme, "SmartGetAttributes", "a{sv}", "0"))
                attributes = attributes[0] if isinstance(attributes, list) and attributes else {}
                drive.update(kind="nvme", hours=hours, kelvin=self.prop(path, nvme, "SmartTemperature"),
                             warnings=self.prop(path, nvme, "SmartCriticalWarning") or [],
                             used=attributes.get("percent_used"), spare=attributes.get("avail_spare"),
                             spareLimit=attributes.get("spare_thresh"), mediaErrors=attributes.get("media_errors"))
            elif self.prop(path, ata, "SmartSupported"):
                seconds = self.prop(path, ata, "SmartPowerOnSeconds")
                drive.update(kind="ata", hours=(seconds or 0) // 3600, kelvin=self.prop(path, ata, "SmartTemperature"),
                             failing=bool(self.prop(path, ata, "SmartFailing")),
                             badSectors=self.prop(path, ata, "SmartNumBadSectors") or 0,
                             attributesFailing=self.prop(path, ata, "SmartNumAttributesFailing") or 0)
            drives.append(drive)
        return drives


def drive_status(d):
    """(level, reason, number): level "ok", "warn" or "fail"; the reason is a code the widget translates."""
    if d.get("failing") or d.get("attributesFailing"):
        return "fail", "failing", 0
    if d.get("warnings"):
        return "fail", "criticalWarning", 0
    if d.get("spare") is not None and d.get("spareLimit") is not None and d["spare"] <= d["spareLimit"]:
        return "fail", "noSpare", d["spare"]
    if d.get("badSectors"):
        return "warn", "badSectors", d["badSectors"]
    if d.get("mediaErrors"):
        return "warn", "mediaErrors", d["mediaErrors"]
    if d.get("used") is not None and d["used"] >= 90:
        return "warn", "wornOut", d["used"]
    return "ok", "", 0


def disk_health_view(drives):
    if drives is None:
        return {"available": False}
    rows = []
    for d in drives:
        level, reason, count = drive_status(d) if d.get("kind") else ("none", "", 0)
        kelvin = d.get("kelvin") or 0
        rows.append({"model": d["model"], "level": level, "reason": reason, "count": count,
                     "temperature": "%.0f °C" % (kelvin - 273.15) if kelvin > 200 else "",
                     "hours": d.get("hours"), "worn": d.get("used")})
    order = {"fail": 0, "warn": 1, "ok": 2, "none": 3}
    rows.sort(key=lambda r: (order[r["level"]], r["model"].lower()))
    return {"available": True, "drives": rows, "problems": sum(1 for r in rows if r["level"] in ("warn", "fail"))}


# --- disk activity (41) ---

def whole_disks(block="/sys/block"):
    """Real disks: no partitions, loop, ram or zram devices."""
    try:
        names = os.listdir(block)
    except OSError:
        return set()
    return {n for n in names if not n.startswith(("loop", "ram", "zram", "dm-", "md", "sr", "fd"))}


class DiskActivity:
    """Bytes per second read and written per disk, from /proc/diskstats."""

    def __init__(self, path="/proc/diskstats", block="/sys/block", clock=time.monotonic):
        self.path, self.block, self.clock = path, block, clock
        self.previous = None

    def read(self):
        text = _read(self.path)
        if text is None:
            return None
        disks = whole_disks(self.block)
        now = self.clock()
        counts = {}
        for line in text.splitlines():
            f = line.split()
            if len(f) >= 10 and f[2] in disks:
                counts[f[2]] = (int(f[5]) * SECTOR, int(f[9]) * SECTOR)
        before, self.previous = self.previous, (now, counts)
        if not before or now <= before[0]:
            return {}
        seconds = now - before[0]
        return {name: (max(0, (r - before[1][name][0]) / seconds), max(0, (w - before[1][name][1]) / seconds))
                for name, (r, w) in counts.items() if name in before[1]}


def disk_activity_view(rates, models=None, pick=""):
    """pick: the disks ticked in the settings ("nvme0n1=System" per line), all when none is."""
    if rates is None:
        return {"available": False}
    models = models or {}
    chosen = {}
    for line in str(pick or "").splitlines():
        name, _, label = line.partition("=")
        if name.strip():
            chosen[name.strip()] = label.strip()
    rows = [{"name": chosen.get(n) or models.get(n) or n, "device": n, "read": _amount(r) + "/s",
             "write": _amount(w) + "/s", "readRate": r, "writeRate": w}
            for n, (r, w) in sorted(rates.items()) if not chosen or n in chosen]
    top = max([1.0] + [max(r["readRate"], r["writeRate"]) for r in rows])
    for r in rows:
        r["readFill"], r["writeFill"] = r["readRate"] / top, r["writeRate"] / top
    return {"available": True, "disks": rows,
            "read": _amount(sum(r["readRate"] for r in rows)) + "/s",
            "write": _amount(sum(r["writeRate"] for r in rows)) + "/s"}


def disk_models(block="/sys/block", udev="/run/udev/data"):
    """Disk names: udev's ID_MODEL (the kernel cuts SATA names at 16 characters), else sysfs."""
    out = {}
    for name in whole_disks(block):
        model = ""
        number = (_read(Path(block) / name / "dev") or "").strip()
        for line in (_read(Path(udev) / ("b" + number)) or "").splitlines() if number else []:
            if line.startswith("E:ID_MODEL="):
                model = line.split("=", 1)[1].replace("_", " ").strip()
        model = model or (_read(Path(block) / name / "device" / "model") or "").strip()
        if model:
            out[name] = model
    return out


# --- swap and zram (42) ---

def swap_info(swaps="/proc/swaps", block="/sys/block"):
    """{"devices": [...], "zram": [...]}, None when /proc/swaps can't be read."""
    text = _read(swaps)
    if text is None:
        return None
    devices = []
    for line in text.splitlines()[1:]:
        f = line.split()
        if len(f) >= 4:
            devices.append({"name": f[0], "size": int(f[2]) * 1024, "used": int(f[3]) * 1024})
    zram = []
    for d in devices:
        name = d["name"].rsplit("/", 1)[-1]
        if name.startswith("zram"):
            stat = (_read(Path(block) / name / "mm_stat") or "").split()
            if len(stat) >= 3:
                zram.append({"name": name, "original": int(stat[0]), "compressed": int(stat[1]),
                             "memory": int(stat[2])})
    return {"devices": devices, "zram": zram}


def swap_view(info):
    if info is None:
        return {"available": False}
    size = sum(d["size"] for d in info["devices"])
    used = sum(d["used"] for d in info["devices"])
    view = {"available": True, "hasSwap": size > 0, "percent": 100.0 * used / size if size else 0.0,
            "used": _amount(used), "size": _amount(size),
            "devices": [{"name": d["name"].rsplit("/", 1)[-1], "used": _amount(d["used"]),
                         "size": _amount(d["size"]), "fill": d["used"] / d["size"] if d["size"] else 0}
                        for d in info["devices"]]}
    original = sum(z["original"] for z in info["zram"])
    memory = sum(z["memory"] for z in info["zram"])
    view["zram"] = bool(info["zram"])
    # Below a megabyte the ratio says nothing (zram's own bookkeeping is larger than the data)
    view["ratio"] = ("%.1f×" % (original / memory)) if memory and original >= 2 ** 20 else "–"
    view["zramMemory"] = _amount(memory)
    return view


# --- systemd services (43) ---

def parse_units(text):
    """The names in the widget's setting: comma or space separated, ".service" added when missing."""
    names = [n.strip() for n in (text or "").replace(",", " ").split() if n.strip()]
    return [n if "." in n else n + ".service" for n in names]


class Services:
    """ActiveState of system units, or of user units when the system doesn't know the name."""

    def __init__(self, run=_run, which=shutil.which):
        self.run = run
        self.present = bool(which("systemctl"))

    def state(self, unit):
        for scope in (["--system"], ["--user"]):
            text = self.run(["systemctl"] + scope + ["show", "-p", "LoadState,ActiveState,SubState", unit])
            values = dict(line.split("=", 1) for line in (text or "").splitlines() if "=" in line)
            if values.get("LoadState") not in (None, "", "not-found"):
                return values.get("ActiveState") or "unknown", values.get("SubState") or "", scope[0][2:]
        return "missing", "", ""

    def read(self, units):
        if not self.present:
            return None
        return [(unit,) + self.state(unit) for unit in units]


def services_view(states):
    if states is None:
        return {"available": False, "reason": "noSystemd"}
    if not states:
        return {"available": False, "reason": "noServices"}
    rows = []
    for unit, active, sub, scope in states:
        level = "ok" if active == "active" else "busy" if active in ("activating", "reloading", "deactivating") \
            else "fail" if active == "failed" else "off"
        rows.append({"name": unit[:-8] if unit.endswith(".service") else unit, "state": sub or active,
                     "level": level, "user": scope == "user"})
    return {"available": True, "services": rows, "down": sum(1 for r in rows if r["level"] in ("fail", "off"))}
