# What the XENEON EDGE widgets 49-53 read and show; none of them needs OpenLinkHub
# Author: wwoutt (2026-12-23), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Logins and sudo (49), kernel and graphics drivers (50), FPS (51) and frame times (52)
# from MangoHud's log files, and the Steam game being played (53). Every reader returns
# None when this computer doesn't have the source, so the widget can say so.

import json
import os
import platform
import re
import shutil
import subprocess
import time
from pathlib import Path

from .systemwidgets import scaled


def _run(args, timeout=20):
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=timeout,
                                env=dict(os.environ, LC_ALL="C"), stdin=subprocess.DEVNULL)
        return result.returncode, result.stdout
    except (OSError, subprocess.SubprocessError):
        return None, ""


def _read(path):
    try:
        return Path(path).read_text(errors="replace")
    except OSError:
        return None


# --- logins and sudo (49) ---

LOGIN_PROGRAMS = ("sudo", "su", "sshd", "login", "sddm-helper", "gdm-password", "polkit-agent-helper-1",
                  "unix_chkpwd", "kscreenlocker_greet", "lightdm", "systemd-logind")


def login_event(source, message):
    """What one log line means: "failed", "sudo", "login" or None."""
    text = message.lower()
    if ("authentication failure" in text or "incorrect password" in text or "failed password" in text
            or "failed login" in text or "invalid user" in text):
        return "failed"
    if source == "sudo" and ("password is required" in text or "not in sudoers" in text):
        return "failed" if "not in sudoers" in text else None     # sudo -n asks without a password
    if source == "sudo" and "command=" in text:
        return "sudo"
    if "session opened for user" in text and source not in ("sudo", "su", "systemd-logind"):
        return "login"
    if source == "sshd" and text.startswith("accepted "):
        return "login"
    return None


class Logins:
    """Logins, sudo use and failed attempts of the last hours, from the system log."""

    def __init__(self, run=_run, which=shutil.which):
        self.run = run
        self.present = bool(which("journalctl"))

    def read(self, hours=24):
        if not self.present:
            return None
        args = ["journalctl", "--since", "-%dh" % hours, "-o", "json", "-q", "--no-pager", "-n", "2000"]
        for program in LOGIN_PROGRAMS:
            args += ["-t", program]
        code, out = self.run(args)
        if code is None:
            return None
        events = []
        for line in out.splitlines():
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            message = entry.get("MESSAGE")
            if not isinstance(message, str):
                continue
            source = entry.get("SYSLOG_IDENTIFIER") or ""
            kind = login_event(source, message)
            if kind:
                events.append({"kind": kind, "source": source, "message": " ".join(message.split()),
                               "time": int(entry.get("__REALTIME_TIMESTAMP") or 0) // 1_000_000})
        return events


def logins_view(events, hours=24, clock=time.time):
    if events is None:
        return {"available": False}
    counts = {"login": 0, "sudo": 0, "failed": 0}
    for e in events:
        counts[e["kind"]] += 1
    latest = sorted(events, key=lambda e: e["time"], reverse=True)[:6]
    return dict(counts, available=True, hours=hours,
                latest=[{"kind": e["kind"], "source": e["source"], "message": e["message"][:140],
                         "time": time.strftime("%H:%M", time.localtime(e["time"]))} for e in latest])


# --- kernel and graphics drivers (50) ---

VENDORS = {"0x10de": "NVIDIA", "0x1002": "AMD", "0x8086": "Intel"}


def gpu_drivers(drm="/sys/class/drm", modules="/sys/module", nvidia="/proc/driver/nvidia/version",
                installed=None):
    """[{vendor, driver, version, open, newer}] of every graphics card; newer: an installed version
    differs from the running one, so a restart is needed."""
    installed = installed or (lambda module: (_run(["modinfo", "-F", "version", module], timeout=5)[1] or "").strip())
    cards = []
    try:
        names = sorted(n for n in os.listdir(drm) if re.fullmatch(r"card\d+", n))
    except OSError:
        return []
    for name in names:
        device = Path(drm) / name / "device"
        try:
            driver = os.path.basename(os.readlink(device / "driver"))
        except OSError:
            driver = ""
        vendor = VENDORS.get((_read(device / "vendor") or "").strip(), "")
        version = (_read(Path(modules) / driver / "version") or "").strip() if driver else ""
        card = {"vendor": vendor or "GPU", "driver": driver or "", "version": version, "open": False, "newer": ""}
        if driver == "nvidia":
            card["open"] = "Open Kernel Module" in (_read(nvidia) or "")
            on_disk = installed("nvidia")
            if version and on_disk and on_disk != version:
                card["newer"] = on_disk
        cards.append(card)
    return cards


def kernel_view(release, cards):
    return {"available": True, "kernel": release,
            "gpus": [{"name": c["vendor"], "driver": c["driver"] or "none",
                      "version": c["version"] + (" (open)" if c["open"] else ""),
                      "ok": bool(c["driver"]), "newer": c["newer"]} for c in cards],
            "restart": any(c["newer"] for c in cards)}


def kernel_release():
    return platform.release()


# --- FPS (51) and frame times (52) from MangoHud's log files ---

def mangohud_folder(config_home=None):
    """output_folder from MangoHud.conf, or None when logging isn't set up."""
    home = Path(config_home or os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    text = _read(home / "MangoHud" / "MangoHud.conf") or ""
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("output_folder") and "=" in line:
            return os.path.expanduser(line.split("=", 1)[1].strip()) or None
    return None


def parse_mangohud(text):
    """The fps and frametime columns of a MangoHud CSV log: [(fps, frame ms)]."""
    rows, columns = [], None
    for line in (text or "").splitlines():
        parts = [p.strip() for p in line.split(",")]
        if "fps" in parts and "frametime" in parts:
            columns = (parts.index("fps"), parts.index("frametime"))
            continue
        if columns:
            try:
                rows.append((float(parts[columns[0]]), float(parts[columns[1]])))
            except (ValueError, IndexError):
                continue
    return rows


class MangoHud:
    """The newest MangoHud log, while a game writes to it (changed in the last few seconds)."""

    FRESH = 5       # seconds

    def __init__(self, clock=time.time):
        self.clock = clock

    def read(self, folder):
        """{"game", "samples"}, {} when no game logs right now, None when logging isn't set up."""
        if not folder or not os.path.isdir(folder):
            return None
        try:
            logs = [p for p in Path(folder).glob("*.csv") if not p.name.endswith("_summary.csv")]
            newest = max(logs, key=lambda p: p.stat().st_mtime) if logs else None
            if newest is None or self.clock() - newest.stat().st_mtime > self.FRESH:
                return {}
            size = newest.stat().st_size
            with open(newest, "rb") as f:
                head = f.read(2048).decode(errors="replace")
                f.seek(max(0, size - 16384))
                tail = f.read().decode(errors="replace")
        except OSError:
            return None
        # The column names are near the top; the newest samples at the end
        header = next((l for l in head.splitlines() if "fps" in l and "frametime" in l), "")
        samples = parse_mangohud(header + "\n" + tail.split("\n", 1)[-1])
        game = re.sub(r"_\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}$", "", newest.stem)
        return {"game": game, "samples": samples[-300:]}


def fps_view(found, count=60):
    if found is None:
        return {"available": False, "reason": "noLog"}
    if not found or not found["samples"]:
        return {"available": True, "playing": False}
    samples = found["samples"][-count:]
    fps = [s[0] for s in samples]
    ordered = sorted(fps)
    low = ordered[max(0, len(ordered) // 100)]      # 1 % low
    return {"available": True, "playing": True, "game": found["game"], "fps": "%.0f" % fps[-1],
            "average": "%.0f" % (sum(fps) / len(fps)), "low": "%.0f" % low, "history": scaled(fps)}


def frametime_view(found, count=200):
    if found is None:
        return {"available": False, "reason": "noLog"}
    if not found or not found["samples"]:
        return {"available": True, "playing": False}
    times = [s[1] for s in found["samples"][-count:]]
    average = sum(times) / len(times)
    spikes = sum(1 for t in times if t > 2 * average)
    return {"available": True, "playing": True, "game": found["game"], "frametime": "%.1f ms" % times[-1],
            "average": "%.1f ms" % average, "worst": "%.1f ms" % max(times), "spikes": spikes,
            "history": scaled(times)}


# --- Steam (53) ---

STEAM_ROOTS = ("~/.steam/steam", "~/.local/share/Steam", "~/.var/app/com.valvesoftware.Steam/.local/share/Steam")


def steam_root(roots=STEAM_ROOTS):
    for root in roots:
        path = Path(os.path.expanduser(root))
        if (path / "steamapps").is_dir() or (path / "userdata").is_dir():
            return path.resolve()
    return None


def running_app(proc="/proc"):
    """The app id of the Steam game that runs now (from Steam's launcher), or 0."""
    try:
        pids = [p for p in os.listdir(proc) if p.isdigit()]
    except OSError:
        return 0
    for pid in pids:
        try:
            with open(os.path.join(proc, pid, "cmdline"), "rb") as f:
                cmdline = f.read(4096)
        except OSError:
            continue
        if b"SteamLaunch" in cmdline:
            match = re.search(rb"AppId=(\d+)", cmdline)
            if match and match.group(1) != b"0":
                return int(match.group(1))
    return 0


def playtimes(root):
    """{app id: (minutes, last played)} of the Steam user that played last."""
    best, newest = {}, 0
    for config in Path(root).glob("userdata/*/config/localconfig.vdf"):
        text = _read(config) or ""
        found = {}
        for match in re.finditer(r'"(\d+)"\s*\{([^{}]*)\}', text):
            body = match.group(2)
            minutes = re.search(r'"Playtime"\s*"(\d+)"', body)
            last = re.search(r'"LastPlayed"\s*"(\d+)"', body)
            if minutes or last:
                found[int(match.group(1))] = (int(minutes.group(1)) if minutes else 0, int(last.group(1)) if last else 0)
        latest = max((v[1] for v in found.values()), default=0)
        if latest >= newest:
            best, newest = found, latest
    return best


def app_name(root, app):
    libraries = [Path(root)]
    text = _read(Path(root) / "steamapps" / "libraryfolders.vdf") or ""
    libraries += [Path(p) for p in re.findall(r'"path"\s*"([^"]+)"', text)]
    for library in libraries:
        manifest = _read(library / "steamapps" / ("appmanifest_%d.acf" % app))
        match = re.search(r'"name"\s*"([^"]+)"', manifest or "")
        if match:
            return match.group(1)
    return ""


class Steam:
    def __init__(self, root=None, proc="/proc", clock=time.time):
        self.root = root
        self.proc = proc
        self.clock = clock
        self.session = (0, 0.0)     # app id, start
        self.times = {}
        self.times_at = 0.0

    def read(self):
        root = self.root or steam_root()
        if root is None:
            return None
        now = self.clock()
        if now - self.times_at > 60:
            self.times, self.times_at = playtimes(root), now
        app = running_app(self.proc)
        if app != self.session[0]:
            self.session = (app, now)
        if app:
            minutes = self.times.get(app, (0, 0))[0]
            return {"playing": True, "app": app, "name": app_name(root, app) or "App %d" % app,
                    "total": minutes, "session": int(now - self.session[1])}
        if not self.times:
            return {"playing": False}
        last = max(self.times, key=lambda a: self.times[a][1])
        return {"playing": False, "app": last, "name": app_name(root, last) or "App %d" % last,
                "total": self.times[last][0], "lastPlayed": self.times[last][1]}


def hours_text(minutes):
    return "%d min" % minutes if minutes < 60 else "%.1f h" % (minutes / 60) if minutes < 6000 else "%d h" % (minutes // 60)


def steam_view(found):
    if found is None:
        return {"available": False}
    if "app" not in found:
        return {"available": True, "playing": False, "name": ""}
    view = {"available": True, "playing": found["playing"], "name": found["name"], "total": hours_text(found["total"])}
    if found["playing"]:
        view["session"] = hours_text(found["session"] // 60)
    elif found.get("lastPlayed"):
        view["lastPlayed"] = time.strftime("%d-%m-%Y", time.localtime(found["lastPlayed"]))
    return view
