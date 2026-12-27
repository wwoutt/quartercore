# What the XENEON EDGE widgets 89-93 read
# Author: wwoutt (2026-12-24), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Microphone level (89), speed test (90), devices in the network (91), wifi and the connection
# (92) and VPN / Tailscale (93).
#
# The microphone is read with parec or pw-record and stays on this computer. The speed test
# downloads from and uploads to Cloudflare's speed test (speed.cloudflare.com), only when you
# tap it. The network devices come from the neighbour table of the kernel (ip neigh): no scan
# is sent. Wifi comes from NetworkManager (nmcli) or /proc/net/wireless, VPNs from nmcli and
# tailscale.

import json
import math
import os
import re
import shutil
import socket
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

from . import mediawidgets as mediaw


def _run(args, timeout=5):
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL,
                                env=dict(os.environ, LC_ALL="C"))
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout if result.returncode == 0 else None


# --- microphone level (89) ---

def mic_command(which=shutil.which, device=""):
    if device and not re.fullmatch(r"[\w.:@-]{1,200}", device):
        device = ""
    if which("parec"):
        return ["parec", "--device=" + (device or "@DEFAULT_SOURCE@"), "--raw", "--format=s16le", "--rate=%d" % mediaw.RATE,
                "--channels=1", "--latency-msec=30"]
    if which("pw-record"):
        return ["pw-record"] + (["--target", device] if device else []) + [
            "--rate", str(mediaw.RATE), "--channels", "1", "--format", "s16", "-"]
    return None


def level(samples):
    """RMS and peak of signed 16-bit samples as 0-1 on a -60..0 dB scale."""
    if not samples:
        return {"rms": 0.0, "peak": 0.0}
    peak = max(abs(s) for s in samples) / 32768.0
    rms = math.sqrt(sum(s * s for s in samples) / len(samples)) / 32768.0

    def scale(value):
        return round(max(0.0, min(1.0, (20 * math.log10(value + 1e-9) + 60) / 60)), 3)
    return {"rms": scale(rms), "peak": scale(peak)}


class MicCapture(mediaw.Capture):
    def __init__(self, which=shutil.which, popen=subprocess.Popen):
        super().__init__(which, popen)
        self.which = which
        self.device = ""
        self.command = mic_command(which)

    def use(self, device):
        """Listen to another microphone (a pactl source name, empty for the default one)."""
        device = str(device or "")
        if device != self.device:
            self.stop()
            self.device = device
            self.command = mic_command(self.which, device)

    def level(self):
        with self.lock:
            samples = list(self.samples)
            fresh = time.monotonic() - self.last < 1
        return level(samples) if fresh else {"rms": 0.0, "peak": 0.0}


def mic_view(present, found, device=""):
    """found: the microphones from desktopwidgets.Audio (inputs), or None; device: the chosen one or ""."""
    if not present:
        return {"available": False, "reason": "noCapture"}
    inputs = (found or {}).get("inputs")
    mic = next((d for d in inputs or [] if (d.get("name") == device if device else d.get("default"))), None)
    if inputs is not None and mic is None:
        return {"available": False, "reason": "noMicrophone"}
    return {"available": True, "name": (mic or {}).get("description") or "",
            "mute": bool((mic or {}).get("mute")), "volume": (mic or {}).get("volume"), "device": (mic or {}).get("name") or ""}


# --- speed test (90) ---

SPEED_HOST = "https://speed.cloudflare.com"


class SpeedTest:
    """Cloudflare speed test: latency, then download and upload for a few seconds each."""

    def __init__(self, opener=None, clock=time.monotonic, seconds=6, path=None):
        self.opener = opener or urllib.request.build_opener()
        self.clock = clock
        self.seconds = seconds
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
        self.path = Path(path) if path else base / "quartercore" / "speedtest.json"
        self.state = {"phase": "idle"}
        try:
            last = json.loads(self.path.read_text())
            if isinstance(last, dict) and "download" in last:
                self.state = dict(last, phase="done")
        except (OSError, ValueError):
            pass
        self.lock = threading.Lock()

    def _request(self, url, data=None):
        request = urllib.request.Request(url, data=data, headers={"User-Agent": "Quartercore"})
        return self.opener.open(request, timeout=15)

    def _set(self, **changes):
        with self.lock:
            self.state = dict(self.state, **changes)

    def start(self):
        with self.lock:
            if self.state.get("phase") in ("latency", "download", "upload"):
                return False
            self.state = {"phase": "latency", "progress": 0}
        threading.Thread(target=self._run, daemon=True).start()
        return True

    def _run(self):
        try:
            pings = []
            for _ in range(5):
                begin = self.clock()
                with self._request(SPEED_HOST + "/__down?bytes=0") as response:
                    response.read()
                pings.append((self.clock() - begin) * 1000)
            pings.sort()
            latency = pings[len(pings) // 2]
            jitter = sum(abs(a - b) for a, b in zip(pings, pings[1:])) / max(1, len(pings) - 1)
            self._set(phase="download", latency=round(latency, 1), jitter=round(jitter, 1))
            download = self._download()
            self._set(phase="upload", download=download)
            upload = self._upload()
            result = {"latency": round(latency, 1), "jitter": round(jitter, 1), "download": download,
                      "upload": upload, "at": time.time()}
            self._set(phase="done", **result)
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                self.path.write_text(json.dumps(result))
            except OSError:
                pass
        except Exception as error:
            self._set(phase="error", error=str(getattr(error, "reason", error))[:200])

    def _download(self):
        total, begin = 0, self.clock()
        size = 1 << 20
        while self.clock() - begin < self.seconds:
            with self._request(SPEED_HOST + "/__down?bytes=%d" % size) as response:
                while True:
                    chunk = response.read(1 << 16)
                    if not chunk:
                        break
                    total += len(chunk)
            elapsed = max(1e-3, self.clock() - begin)
            self._set(download=round(total * 8 / elapsed / 1e6, 1), progress=min(1, elapsed / self.seconds))
            size = min(size * 2, 100 << 20)
        return round(total * 8 / max(1e-3, self.clock() - begin) / 1e6, 1)

    def _upload(self):
        total, begin = 0, self.clock()
        size = 1 << 20
        while self.clock() - begin < self.seconds:
            with self._request(SPEED_HOST + "/__up", data=bytes(size)) as response:
                response.read()
            total += size
            elapsed = max(1e-3, self.clock() - begin)
            self._set(upload=round(total * 8 / elapsed / 1e6, 1), progress=min(1, elapsed / self.seconds))
            size = min(size * 2, 32 << 20)
        return round(total * 8 / max(1e-3, self.clock() - begin) / 1e6, 1)

    def view(self):
        with self.lock:
            return dict(self.state, available=True)


# --- devices in the network (91) ---

ONLINE_STATES = {"REACHABLE", "DELAY", "PROBE"}
SEEN_STATES = {"STALE", "PERMANENT", "NOARP"}


def parse_neigh(text):
    """`ip -j neigh` -> [{ip, mac, dev, online}] for devices with a hardware address."""
    try:
        rows = json.loads(text or "[]")
    except ValueError:
        return None
    found = []
    for row in rows if isinstance(rows, list) else []:
        states = set(row.get("state") or [])
        if not row.get("lladdr") or not (states & (ONLINE_STATES | SEEN_STATES)):
            continue
        if row.get("dst", "").startswith("fe80:"):
            continue
        found.append({"ip": row.get("dst", ""), "mac": row["lladdr"].lower(), "dev": row.get("dev", ""),
                      "online": bool(states & ONLINE_STATES)})
    return found


def ip_key(ip):
    try:
        return (0, tuple(int(p) for p in ip.split(".")))
    except ValueError:
        return (1, ip)


def parse_names(text):
    """ "NAS=192.168.1.10 | Printer=aa:bb:cc:dd:ee:ff" -> {ip or mac (lower case): name}."""
    names = {}
    for part in (text or "").split("|"):
        name, sep, address = part.partition("=")
        if sep and name.strip() and address.strip():
            names[address.strip().lower()] = name.strip()
    return names


class Neighbours:
    """The neighbour table, with host names from reverse DNS (looked up once per address)."""

    def __init__(self, run=_run, which=shutil.which, resolve=None):
        self.run = run
        self.present = bool(which("ip"))
        self.resolve = resolve or self._resolve
        self.names = {}

    @staticmethod
    def _resolve(ip):
        try:
            return socket.gethostbyaddr(ip)[0].split(".")[0]
        except (OSError, UnicodeError):
            return ""

    def read(self, lookup=True):
        if not self.present:
            return None
        rows = parse_neigh(self.run(["ip", "-j", "neigh"]))
        if rows is None:
            return None
        for row in rows:
            if lookup and row["ip"] not in self.names and len(self.names) < 1000:
                self.names[row["ip"]] = self.resolve(row["ip"])
            row["host"] = self.names.get(row["ip"], "")
        return rows


def neighbours_view(rows, settings):
    if rows is None:
        return {"available": False}
    names = parse_names(settings.get("names"))
    devices = []
    for row in rows:
        name = names.get(row["ip"].lower()) or names.get(row["mac"]) or row.get("host") or ""
        devices.append({"ip": row["ip"], "mac": row["mac"], "name": name, "online": row["online"],
                        "known": bool(names.get(row["ip"].lower()) or names.get(row["mac"]))})
    if settings.get("onlineOnly"):
        devices = [d for d in devices if d["online"]]
    hidden = {h.lower() for h in re.split(r"[\s,|]+", settings.get("hidden") or "") if h}
    if hidden:
        devices = [d for d in devices if d["ip"].lower() not in hidden and d["mac"].lower() not in hidden]
    devices.sort(key=lambda d: (not d["known"], ip_key(d["ip"])))
    return {"available": True, "devices": devices, "online": sum(d["online"] for d in devices),
            "count": len(devices)}


# --- wifi and connection (92) ---

def nmcli_fields(line):
    """One line of `nmcli -t` output: fields split on ':' with '\\:' kept."""
    fields, current, escaped = [], "", False
    for char in line:
        if escaped:
            current += char
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == ":":
            fields.append(current)
            current = ""
        else:
            current += char
    fields.append(current)
    return fields


def parse_wireless(text):
    """/proc/net/wireless -> {interface: link quality 0-100}."""
    found = {}
    for line in (text or "").splitlines()[2:]:
        name, _, rest = line.partition(":")
        parts = rest.split()
        if len(parts) >= 2:
            try:
                found[name.strip()] = max(0, min(100, round(float(parts[1].rstrip(".")) / 70 * 100)))
            except ValueError:
                pass
    return found


def band(frequency):
    if frequency >= 5925:
        return "6 GHz"
    if frequency >= 4900:
        return "5 GHz"
    return "2.4 GHz" if frequency else ""


class Connection:
    """The active connection: wifi (SSID, signal, rate) or wired (speed), with the IP address."""

    def __init__(self, run=_run, which=shutil.which, sys_net="/sys/class/net", proc="/proc/net/wireless"):
        self.run = run
        self.nmcli = bool(which("nmcli"))
        self.sys_net = Path(sys_net)
        self.proc = Path(proc)

    def _addresses(self):
        text = self.run(["ip", "-j", "addr", "show", "up"])
        try:
            rows = json.loads(text or "[]")
        except ValueError:
            return {}
        out = {}
        for row in rows:
            for address in row.get("addr_info") or []:
                if address.get("family") == "inet" and address.get("scope") == "global":
                    out.setdefault(row.get("ifname"), address.get("local"))
        return out

    def _speed(self, device):
        try:
            value = int((self.sys_net / device / "speed").read_text().strip())
            return value if value > 0 else None
        except (OSError, ValueError):
            return None

    def read(self):
        addresses = self._addresses()
        if self.nmcli:
            devices = self.run(["nmcli", "--colors", "no", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION",
                                "device", "status"])
            if devices is not None:
                wifi = None
                text = self.run(["nmcli", "--colors", "no", "-t", "-f",
                                 "ACTIVE,SSID,SIGNAL,RATE,SECURITY,CHAN,FREQ,DEVICE", "device", "wifi", "list",
                                 "--rescan", "no"]) or ""
                for line in text.splitlines():
                    f = nmcli_fields(line)
                    if len(f) >= 8 and f[0] == "yes":
                        frequency = int(re.sub(r"\D", "", f[6]) or 0)
                        wifi = {"ssid": f[1], "signal": int(f[2] or 0), "rate": f[3], "security": f[4],
                                "channel": f[5], "band": band(frequency), "device": f[7]}
                links = []
                for line in devices.splitlines():
                    f = nmcli_fields(line)
                    if len(f) >= 4 and f[1] in ("ethernet", "wifi") and f[2] == "connected":
                        links.append({"device": f[0], "type": f[1], "name": f[3]})
                return self._result(wifi, links, addresses, "nmcli")
        quality = {}
        try:
            quality = parse_wireless(self.proc.read_text())
        except OSError:
            pass
        links = []
        try:
            paths = sorted(self.sys_net.iterdir())
        except OSError:
            return None
        for path in paths:
            try:
                if path.name == "lo" or (path / "operstate").read_text().strip() != "up":
                    continue
            except OSError:
                continue
            kind = "wifi" if (path / "wireless").exists() or path.name in quality else "ethernet"
            links.append({"device": path.name, "type": kind, "name": path.name})
        wifi = next(({"ssid": "", "signal": quality[l["device"]], "rate": "", "security": "", "channel": "",
                      "band": "", "device": l["device"]} for l in links if l["device"] in quality), None)
        return self._result(wifi, links, addresses, "sysfs")

    def _result(self, wifi, links, addresses, source):
        wired = [dict(l, speed=self._speed(l["device"]), ip=addresses.get(l["device"], ""))
                 for l in links if l["type"] == "ethernet"]
        if wifi:
            wifi["ip"] = addresses.get(wifi["device"], "")
        return {"wifi": wifi, "wired": wired, "source": source}


def connection_view(found):
    if found is None:
        return {"available": False, "reason": "unknown"}
    if not found["wifi"] and not found["wired"]:
        return {"available": False, "reason": "offline"}
    view = {"available": True, "wired": found["wired"]}
    if found["wifi"]:
        w = found["wifi"]
        view["wifi"] = dict(w, bars=0 if w["signal"] <= 0 else 1 + min(3, w["signal"] // 25))
    return view


# --- VPN and Tailscale (93) ---

VPN_TYPES = {"vpn", "wireguard", "tun"}


class Vpn:
    def __init__(self, run=_run, which=shutil.which):
        self.run = run
        self.which = which

    def read(self):
        found = {"tailscale": None, "connections": []}
        if self.which("tailscale"):
            text = self.run(["tailscale", "status", "--json"], timeout=5)
            found["tailscale"] = parse_tailscale(text) if text else {"state": "NotRunning"}
        if self.which("nmcli"):
            text = self.run(["nmcli", "--colors", "no", "-t", "-f", "NAME,UUID,TYPE,ACTIVE", "connection", "show"])
            for line in (text or "").splitlines():
                f = nmcli_fields(line)
                if len(f) >= 4 and f[2] in VPN_TYPES and "tailscale" not in f[0].lower():
                    found["connections"].append({"name": f[0], "uuid": f[1], "type": f[2], "active": f[3] == "yes"})
        if found["tailscale"] is None and not found["connections"] and not self.which("nmcli"):
            return None
        return found

    def toggle(self, uuid, active):
        if not re.fullmatch(r"[0-9a-fA-F-]{8,64}", uuid or ""):
            return False
        return self.run(["nmcli", "connection", "down" if active else "up", "uuid", uuid], timeout=30) is not None


def parse_tailscale(text):
    try:
        data = json.loads(text)
    except ValueError:
        return {"state": "NotRunning"}
    peers = list((data.get("Peer") or {}).values())
    me = data.get("Self") or {}
    exit_node = next((p.get("HostName") for p in peers if p.get("ExitNode")), "")
    return {"state": data.get("BackendState") or "Unknown", "host": me.get("HostName") or "",
            "ip": next(iter(me.get("TailscaleIPs") or []), ""),
            "tailnet": (data.get("CurrentTailnet") or {}).get("Name") or "",
            "peers": len(peers), "online": sum(1 for p in peers if p.get("Online")), "exitNode": exit_node}


def vpn_view(found):
    if found is None or (found["tailscale"] is None and not found["connections"]):
        return {"available": False}
    return {"available": True, "tailscale": found["tailscale"], "connections": found["connections"][:6],
            "secure": bool((found["tailscale"] or {}).get("state") == "Running"
                           or any(c["active"] for c in found["connections"]))}
