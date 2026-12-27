# What the XENEON EDGE widgets 29 and up show, from the raw data the kiosk gathers
# Author: wwoutt (2026-12-23), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Pure functions, kept out of edge.py so that file doesn't keep growing:
# RGB brightness (29), headset (30), microphone (31), battery alert (32), quiet mode (33),
# fan grid (34), temperature sensors (35), firmware (36), CPU cores (37), CPU clocks (38).

import os
import re
import shutil
from pathlib import Path
import subprocess

from .cooler import takes_profile


# --- RGB brightness (29) ---

def brightness_devices(devices):
    """Devices (/api/devices/<serial>) with a brightness slider: serial -> brightness 0-100."""
    out = {}
    for serial, d in (devices or {}).items():
        profile = d.get("DeviceProfile") or {}
        if "BrightnessSlider" in profile:
            try:
                out[serial] = max(0, min(100, int(profile["BrightnessSlider"])))
            except (TypeError, ValueError):
                continue
    return out


def brightness_view(devices, chosen=None):
    if devices is None:
        return {"available": False, "reason": "noOpenLinkHub"}
    found = brightness_devices(devices)
    if not found:
        return {"available": False, "reason": "noDevices"}
    value = chosen if chosen is not None else round(sum(found.values()) / len(found))
    return {"available": True, "value": value, "count": len(found)}


# --- headset (30) ---

def find_headset(devices, serial=""):
    """The headset: the chosen device, or the first one with sidetone or headset zones."""
    for key, d in sorted((devices or {}).items()):
        if serial and key != serial:
            continue
        if serial or d.get("SideToneModes") or (d.get("DeviceProfile") or {}).get("ZoneColors"):
            return key, d
    return None


def headset_widget_view(devices, settings):
    if devices is None:
        return {"available": False, "reason": "noOpenLinkHub"}
    found = find_headset(devices, settings.get("deviceId") or "")
    if found is None:
        return {"available": False, "reason": "noDevices"}
    serial, d = found
    profile = d.get("DeviceProfile") or {}
    users = d.get("userProfiles") or {}
    connected = bool(d.get("Connected", True))
    return {"available": True, "serial": serial, "product": d.get("product") or "", "connected": connected,
            "battery": int(d.get("BatteryLevel") or 0) if d.get("BatteryLevel") is not None else -1,
            "hasSidetone": bool(d.get("SideToneModes")), "sidetone": bool(profile.get("SideTone")),
            "sidetoneValue": int(profile.get("SideToneValue") or 0),
            "profiles": [{"name": n, "active": bool(p.get("Active"))} for n, p in sorted(users.items())]}


# --- microphone (31) ---

def parse_wpctl(text):
    """`wpctl get-volume` -> (volume 0-1, muted), None when it can't be read."""
    match = re.search(r"Volume:\s*([0-9.]+)", text or "")
    if not match:
        return None
    return float(match.group(1)), "[MUTED]" in text


class Microphone:
    """The default microphone of PipeWire (wpctl) or PulseAudio (pactl)."""

    def __init__(self, run=None, which=shutil.which):
        self.run = run or self._run
        self.tool = "wpctl" if which("wpctl") else "pactl" if which("pactl") else ""
        self.pactl = bool(which("pactl"))

    @staticmethod
    def _run(args):
        try:
            return subprocess.run(args, capture_output=True, text=True, timeout=2,
                                  env=dict(os.environ, LC_ALL="C")).stdout
        except (OSError, subprocess.SubprocessError):
            return ""

    @staticmethod
    def _named(device):
        return bool(device) and re.fullmatch(r"[\w.:@-]{1,200}", str(device)) is not None

    def read(self, device=""):
        """(volume 0-1, muted) or None; device: a pactl source name, empty for the default one."""
        if self._named(device) and self.pactl:
            mute = self.run(["pactl", "get-source-mute", device])
            volume = re.search(r"(\d+)%", self.run(["pactl", "get-source-volume", device]))
            if "Mute:" not in mute:
                return None
            return (int(volume.group(1)) / 100 if volume else 0.0), "yes" in mute.split("Mute:")[1]
        if self.tool == "wpctl":
            return parse_wpctl(self.run(["wpctl", "get-volume", "@DEFAULT_AUDIO_SOURCE@"]))
        if self.tool == "pactl":
            mute = self.run(["pactl", "get-source-mute", "@DEFAULT_SOURCE@"])
            volume = re.search(r"(\d+)%", self.run(["pactl", "get-source-volume", "@DEFAULT_SOURCE@"]))
            if "Mute:" not in mute:
                return None
            return (int(volume.group(1)) / 100 if volume else 0.0), "yes" in mute.split("Mute:")[1]
        return None

    def toggle(self, device=""):
        if self._named(device) and self.pactl:
            self.run(["pactl", "set-source-mute", device, "toggle"])
        elif self.tool == "wpctl":
            self.run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", "toggle"])
        elif self.tool == "pactl":
            self.run(["pactl", "set-source-mute", "@DEFAULT_SOURCE@", "toggle"])


def microphone_view(reading):
    if reading is None:
        return {"available": False}
    volume, muted = reading
    return {"available": True, "muted": muted, "volume": "%d %%" % round(volume * 100)}


# --- battery alert (32) ---

def battery_alert_view(rows, settings):
    """Battery alert: the devices at or below the limit, lowest first."""
    try:
        limit = int(settings.get("limit") or 20)
    except (TypeError, ValueError):
        limit = 20
    low = sorted((r for r in rows if r["level"] <= limit and not r.get("charging")), key=lambda r: r["level"])
    return {"available": True, "limit": limit, "count": len(rows),
            "low": [{"name": r["name"], "level": "%d %%" % r["level"]} for r in low]}


# --- quiet mode (33) ---

def speed_hubs(devices, wanted=""):
    """Devices with fan or pump channels: serial -> the speed profiles of those channels.
    With wanted: only the channels that can have that profile."""
    out = {}
    for serial, d in (devices or {}).items():
        # Only channels with a speed profile: a power supply fan has a fan mode instead
        profiles = [c["profile"] for c in (d.get("devices") or {}).values()
                    if c.get("HasSpeed") and c.get("profile") and (not wanted or takes_profile(c, wanted))]
        if profiles:
            out[serial] = profiles
    return out


def quiet_view(devices, settings):
    if devices is None:
        return {"available": False, "reason": "noOpenLinkHub"}
    quiet = settings.get("quietProfile") or "Quiet"
    # A fan the motherboard drives never gets the quiet profile, so it doesn't count
    hubs = speed_hubs(devices, quiet)
    if not hubs:
        return {"available": False, "reason": "noDevices"}
    every = [p for profiles in hubs.values() for p in profiles]
    return {"available": True, "quiet": bool(every) and all(p == quiet for p in every),
            "quietProfile": quiet, "normalProfile": settings.get("normalProfile") or "Normal",
            "current": max(set(every), key=every.count) if every else ""}


# --- fan grid (34) and temperature sensors (35), from /api/stats/devices ---

def _number(text):
    match = re.search(r"-?[0-9]+(?:\.[0-9]+)?", str(text or ""))
    return float(match.group(0)) if match else None


def _channels(devices, serial=""):
    """(device serial, channel, sensor) of all devices, or of the chosen one, in a fixed order."""
    for key, d in sorted((devices or {}).items()):
        if serial and key != serial:
            continue
        for channel, sensor in sorted((d.get("Devices") or {}).items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 0):
            yield key, channel, sensor


def fan_grid_view(devices, settings):
    if devices is None:
        return {"available": False, "reason": "noOpenLinkHub"}
    try:
        maximum = max(1, int(settings.get("max") or 3000))
    except (TypeError, ValueError):
        maximum = 3000
    fans = []
    for _serial, _channel, sensor in _channels(devices, settings.get("deviceId") or ""):
        rpm = _number(sensor.get("Speed"))
        if rpm is None:
            continue
        fans.append({"name": sensor.get("Device") or "", "rpm": "%d" % round(rpm),
                     "fill": max(0.0, min(1.0, rpm / maximum)), "stopped": rpm <= 0})
    if not fans:
        return {"available": False, "reason": "noDevices"}
    return {"available": True, "fans": fans}


def sensors_view(devices, settings, convert=lambda c, unit: c):
    """Every temperature of the devices; red from the warning temperature."""
    if devices is None:
        return {"available": False, "reason": "noOpenLinkHub"}
    unit = settings.get("unit") or "°C"
    try:
        warn = float(settings.get("warnAt") or 50)
    except (TypeError, ValueError):
        warn = 50.0
    rows = []
    for _serial, _channel, sensor in _channels(devices, settings.get("deviceId") or ""):
        if not sensor.get("TemperatureString") or sensor.get("Temperature") is None:
            continue
        celsius = float(sensor["Temperature"])
        rows.append({"name": sensor.get("Device") or "", "value": "%.1f" % convert(celsius, unit),
                     "warn": celsius >= warn})
    if not rows:
        return {"available": False, "reason": "noDevices"}
    return {"available": True, "unit": unit, "sensors": rows}


# --- firmware (36), from the full device data ---

def firmware_view(devices):
    if devices is None:
        return {"available": False, "reason": "noOpenLinkHub"}
    rows = []
    for serial, d in devices.items():
        firmware = str(d.get("firmware") or "").strip()
        rows.append({"name": d.get("product") or serial,
                     "firmware": "" if firmware.lower() in ("", "n/a", "0", "0.0.0") else firmware})
    if not rows:
        return {"available": False, "reason": "noDevices"}
    rows.sort(key=lambda r: r["name"].lower())
    return {"available": True, "devices": rows}


# --- CPU cores (37) and clocks (38), from /proc and /sys ---

def _read(path):
    try:
        return Path(path).read_text()
    except OSError:
        return ""


class CpuCores:
    """Load per core since the previous call, from the cpuN lines of /proc/stat."""

    def __init__(self, path="/proc/stat"):
        self.path = path
        self.previous = {}

    def read(self):
        loads = []
        for line in _read(self.path).splitlines():
            fields = line.split()
            if not fields or not fields[0].startswith("cpu") or fields[0] == "cpu" or len(fields) < 8:
                continue
            values = [int(f) for f in fields[1:8]]
            total, idle = sum(values), values[3] + values[4]
            before = self.previous.get(fields[0])
            self.previous[fields[0]] = (total, idle)
            if before and total > before[0]:
                loads.append(100.0 * (1 - (idle - before[1]) / (total - before[0])))
            else:
                loads.append(None)
        if not loads or all(v is None for v in loads):
            return [] if loads else None
        return [max(0.0, min(100.0, v or 0.0)) for v in loads]


def cpu_clocks(root="/sys/devices/system/cpu", cpuinfo="/proc/cpuinfo"):
    """MHz per core: cpufreq when the kernel has it, else /proc/cpuinfo; None when neither is there."""
    found = []
    for folder in Path(root).glob("cpu[0-9]*"):
        khz = _read(folder / "cpufreq" / "scaling_cur_freq").strip()
        if khz.isdigit():
            found.append((int(folder.name[3:]), int(khz) / 1000))
    if found:
        return [mhz for _cpu, mhz in sorted(found)]
    mhz = [float(line.split(":")[1]) for line in _read(cpuinfo).splitlines()
           if line.startswith("cpu MHz") and ":" in line]
    return mhz or None


def cores_view(loads):
    if loads is None:
        return {"available": False}
    if not loads:
        return {"available": True, "cores": [], "average": ""}    # the first reading has no difference yet
    return {"available": True, "average": "%d %%" % round(sum(loads) / len(loads)),
            "cores": [{"value": round(v), "fill": v / 100} for v in loads]}


def clocks_view(mhz):
    if not mhz:
        return {"available": False}
    top = max(mhz)
    return {"available": True, "average": "%.2f GHz" % (sum(mhz) / len(mhz) / 1000),
            "highest": "%.2f GHz" % (top / 1000),
            "cores": [{"value": "%.1f" % (v / 1000), "fill": v / top if top else 0} for v in mhz]}
