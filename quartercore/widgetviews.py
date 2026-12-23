# What the XENEON EDGE widgets 29 and up show, from the raw data the kiosk gathers
# Author: wwoutt (2026-12-23), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Pure functions, kept out of edge.py so that file doesn't keep growing:
# RGB brightness (29), headset (30), microphone (31), battery alert (32), quiet mode (33).

import os
import re
import shutil
import subprocess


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

    @staticmethod
    def _run(args):
        try:
            return subprocess.run(args, capture_output=True, text=True, timeout=2,
                                  env=dict(os.environ, LC_ALL="C")).stdout
        except (OSError, subprocess.SubprocessError):
            return ""

    def read(self):
        """(volume 0-1, muted) or None."""
        if self.tool == "wpctl":
            return parse_wpctl(self.run(["wpctl", "get-volume", "@DEFAULT_AUDIO_SOURCE@"]))
        if self.tool == "pactl":
            mute = self.run(["pactl", "get-source-mute", "@DEFAULT_SOURCE@"])
            volume = re.search(r"(\d+)%", self.run(["pactl", "get-source-volume", "@DEFAULT_SOURCE@"]))
            if "Mute:" not in mute:
                return None
            return (int(volume.group(1)) / 100 if volume else 0.0), "yes" in mute.split("Mute:")[1]
        return None

    def toggle(self):
        if self.tool == "wpctl":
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

def speed_hubs(devices):
    """Devices with fan or pump channels: serial -> the speed profiles of those channels."""
    out = {}
    for serial, d in (devices or {}).items():
        # Only channels with a speed profile: a power supply fan has a fan mode instead
        profiles = [c["profile"] for c in (d.get("devices") or {}).values() if c.get("HasSpeed") and c.get("profile")]
        if profiles:
            out[serial] = profiles
    return out


def quiet_view(devices, settings):
    if devices is None:
        return {"available": False, "reason": "noOpenLinkHub"}
    hubs = speed_hubs(devices)
    if not hubs:
        return {"available": False, "reason": "noDevices"}
    quiet = settings.get("quietProfile") or "Quiet"
    every = [p for profiles in hubs.values() for p in profiles]
    return {"available": True, "quiet": bool(every) and all(p == quiet for p in every),
            "quietProfile": quiet, "normalProfile": settings.get("normalProfile") or "Normal",
            "current": max(set(every), key=every.count) if every else ""}
