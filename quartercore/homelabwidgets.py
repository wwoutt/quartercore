# What the XENEON EDGE widgets 94-98 read
# Author: wwoutt (2026-12-24), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# External IP address and provider (94), a ping monitor for chosen addresses (95), TrueNAS
# pools, storage and alerts (96), the latest camera images of Frigate or Home Assistant (97)
# and a doorbell that shows the camera when it rings (98).
#
# The external IP comes from ipinfo.io (free, no account); it sees your IP address, as every
# site does. TrueNAS is read over its JSON-RPC API (wss://<nas>/api/current) with an API key;
# TrueNAS refuses API keys over plain http, so only wss is used. Camera images go through
# Python (so a Home Assistant token never reaches QML) and are drawn by image://snapshot.

import base64
import collections
import json
import os
import re
import shutil
import socket
import ssl
import struct
import threading
import time
import urllib.parse
import urllib.request

from . import onlinewidgets as online

USER_AGENT = "Quartercore"


def _get(url, headers=None, timeout=10, limit=8 << 20, context=None):
    request = urllib.request.Request(url, headers=dict({"User-Agent": USER_AGENT}, **(headers or {})))
    with urllib.request.urlopen(request, timeout=timeout, context=context) as response:
        return response.read(limit + 1)[:limit], response.headers.get("Content-Type", "")


# --- external IP (94) ---

def fetch_external(get=_get):
    """ipinfo.io: ip, provider, city and country; api.ipify.org for the address alone when that fails."""
    try:
        data = json.loads(get("https://ipinfo.io/json", timeout=8)[0])
        if data.get("ip"):
            org = data.get("org") or ""
            return {"ip": data["ip"], "provider": re.sub(r"^AS\d+\s+", "", org), "asn": org.split(" ")[0]
                    if org.startswith("AS") else "", "city": data.get("city") or "", "country": data.get("country") or ""}
    except Exception:
        pass
    text = get("https://api.ipify.org", timeout=8)[0].decode().strip()
    if not re.fullmatch(r"[0-9a-fA-F:.]{3,45}", text):
        raise ValueError("no address")
    return {"ip": text, "provider": "", "asn": "", "city": "", "country": ""}


def external_view(found, settings):
    if found is None:
        return {"available": False, "reason": "loading"}
    if found.get("error"):
        return {"available": False, "reason": "offline"}
    return dict(found, available=True, hidden=bool(settings.get("hideIp")),
                masked=mask(found["ip"]), changedAt=found.get("changedAt", 0))


def mask(ip):
    if ":" in ip:
        return ":".join(ip.split(":")[:2]) + ":…"
    parts = ip.split(".")
    return ".".join(parts[:1] + ["•••"] * (len(parts) - 1)) if len(parts) == 4 else "•••"


# --- ping monitor (95) ---

HOST = re.compile(r"[A-Za-z0-9.\-:\[\]]{1,255}")


def parse_targets(text, count=12):
    """ "NAS=192.168.1.10 | Site=example.org:443" -> [{name, host, port}]."""
    targets = []
    for part in (text or "").split("|"):
        name, sep, address = part.partition("=")
        address = (address if sep else name).strip()
        name = name.strip() if sep else address
        host, port = address, 0
        found = re.fullmatch(r"(.+):(\d{1,5})", address)
        if found and found.group(1).count(":") == 0:
            host, port = found.group(1), int(found.group(2))
        if host and HOST.fullmatch(host) and not host.startswith("-") and port <= 65535:
            targets.append({"name": name or host, "host": host.strip("[]"), "port": port})
        if len(targets) == count:
            break
    return targets


class PingMonitor:
    """Pings every target at once (ICMP, or TCP when a port is given or there is no ping program)
    and keeps the last 30 results per target."""

    def __init__(self, icmp=online._ping_icmp, tcp=online._ping_tcp, which=shutil.which):
        self.icmp, self.tcp, self.which = icmp, tcp, which
        self.history = {}

    def measure(self, target):
        if target["port"]:
            return self.tcp(target["host"], target["port"])
        if self.which("ping"):
            return self.icmp(target["host"])
        return self.tcp(target["host"], 80)

    def read(self, targets):
        results, threads = {}, []

        def one(target):
            results[(target["host"], target["port"])] = self.measure(target)
        for target in targets:
            thread = threading.Thread(target=one, args=(target,), daemon=True)
            thread.start()
            threads.append(thread)
        for thread in threads:
            thread.join(10)
        for target in targets:
            key = (target["host"], target["port"])
            self.history.setdefault(key, collections.deque(maxlen=30)).append(results.get(key))
        return {key: list(values) for key, values in self.history.items()}


def pings_view(targets, history):
    if not targets:
        return {"available": False, "reason": "noTargets"}
    rows = []
    for target in targets:
        values = (history or {}).get((target["host"], target["port"]), [])
        last = values[-1] if values else None
        good = [v for v in values if v is not None]
        top = max(good + [1])
        rows.append({"name": target["name"], "host": target["host"], "ms": last, "online": last is not None,
                     "waiting": not values, "uptime": round(100 * len(good) / len(values)) if values else None,
                     "history": [round(v / top, 3) if v is not None else -1 for v in values]})
    return {"available": True, "targets": rows, "down": sum(1 for r in rows if not r["online"] and not r["waiting"])}


# --- TrueNAS (96) ---

class WebSocket:
    """A small blocking WebSocket client (text frames), enough for TrueNAS's JSON-RPC API."""

    def __init__(self, url, verify=True, timeout=10, connect=socket.create_connection):
        parts = urllib.parse.urlsplit(url)
        if parts.scheme not in ("ws", "wss"):
            raise ValueError("not a websocket address")
        port = parts.port or (443 if parts.scheme == "wss" else 80)
        sock = connect((parts.hostname, port), timeout=timeout)
        if parts.scheme == "wss":
            context = ssl.create_default_context()
            if not verify:
                context.check_hostname = False
                context.verify_mode = ssl.CERT_NONE
            sock = context.wrap_socket(sock, server_hostname=parts.hostname)
        self.sock = sock
        key = base64.b64encode(os.urandom(16)).decode()
        path = (parts.path or "/") + ("?" + parts.query if parts.query else "")
        self.sock.sendall(("GET %s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                           "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\nUser-Agent: %s\r\n\r\n"
                           % (path, parts.netloc, key, USER_AGENT)).encode())
        head = b""
        while b"\r\n\r\n" not in head:
            chunk = self.sock.recv(4096)
            if not chunk or len(head) > 65536:
                raise ConnectionError("no websocket answer")
            head += chunk
        head, self.buffer = head.split(b"\r\n\r\n", 1)
        status = head.split(b"\r\n", 1)[0]
        if b" 101 " not in status + b" ":
            raise ConnectionError(status.decode(errors="replace")[:100])

    def _read(self, size):
        while len(self.buffer) < size:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionError("closed")
            self.buffer += chunk
        data, self.buffer = self.buffer[:size], self.buffer[size:]
        return data

    def _frame(self, opcode, payload):
        header = bytes([0x80 | opcode])
        length = len(payload)
        if length < 126:
            header += bytes([0x80 | length])
        elif length < 65536:
            header += bytes([0x80 | 126]) + struct.pack("!H", length)
        else:
            header += bytes([0x80 | 127]) + struct.pack("!Q", length)
        mask_key = os.urandom(4)
        self.sock.sendall(header + mask_key + bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload)))

    def send(self, text):
        self._frame(1, text.encode())

    def recv(self):
        message = b""
        while True:
            first, second = self._read(2)
            opcode, length = first & 0x0F, second & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._read(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._read(8))[0]
            if length > 64 << 20:
                raise ConnectionError("message too big")
            mask_key = self._read(4) if second & 0x80 else None
            payload = self._read(length)
            if mask_key:
                payload = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))
            if opcode == 8:
                raise ConnectionError("closed by the server")
            if opcode == 9:
                self._frame(10, payload)
                continue
            if opcode in (0, 1, 2):
                message += payload
                if first & 0x80:
                    return message.decode(errors="replace")

    def close(self):
        try:
            self._frame(8, b"")
        except OSError:
            pass
        self.sock.close()


class TrueNas:
    """Pools, the space of the pools and the alerts, over JSON-RPC 2.0."""

    def __init__(self, websocket=WebSocket):
        self.websocket = websocket

    def read(self, url, key, verify=True):
        url = nas_url(url)
        if not url:
            raise ValueError("badUrl")
        socket_ = self.websocket(url, verify=verify)
        try:
            ids = iter(range(1, 1000))

            def call(method, params=()):
                number = next(ids)
                socket_.send(json.dumps({"jsonrpc": "2.0", "id": number, "method": method, "params": list(params)}))
                while True:
                    answer = json.loads(socket_.recv())
                    if answer.get("id") == number:
                        break
                if "error" in answer:
                    raise PermissionError(str((answer["error"] or {}).get("message") or "error"))
                return answer.get("result")
            if not call("auth.login_with_api_key", [key]):
                raise PermissionError("key")
            pools = call("pool.query")
            alerts = call("alert.list")
            info = call("system.info")
        finally:
            socket_.close()
        return {"pools": [pool(p) for p in pools or []], "alerts": [alert(a) for a in alerts or []
                                                                     if not a.get("dismissed")],
                "host": (info or {}).get("hostname") or "", "version": (info or {}).get("version") or ""}


def nas_url(text):
    """ "nas.local", "https://nas.local" or "wss://nas.local/api/current" -> wss://…/api/current."""
    text = (text or "").strip().rstrip("/")
    if not text:
        return ""
    if "://" not in text:
        text = "wss://" + text
    parts = urllib.parse.urlsplit(text)
    if parts.scheme in ("https", "wss") and parts.hostname:
        return "wss://%s%s" % (parts.netloc, parts.path if parts.path.startswith("/api") else "/api/current")
    return ""                                 # plain http: TrueNAS would revoke the key


def pool(entry):
    size, free = entry.get("size") or 0, entry.get("free") or 0
    allocated = entry.get("allocated") or max(0, size - free)
    return {"name": entry.get("name") or "?", "status": entry.get("status") or "", "healthy": bool(entry.get("healthy")),
            "size": size, "used": allocated, "fraction": round(allocated / size, 3) if size else 0}


LEVELS = {"CRITICAL": 3, "ALERT": 3, "EMERGENCY": 3, "ERROR": 2, "WARNING": 1, "NOTICE": 0, "INFO": 0}


def alert(entry):
    text = entry.get("formatted") or entry.get("text") or entry.get("klass") or ""
    return {"text": re.sub(r"<[^>]+>", "", str(text))[:300], "level": LEVELS.get(str(entry.get("level")).upper(), 0)}


def truenas_view(settings, found):
    if not settings.get("url") or not settings.get("apiKey"):
        return {"available": False, "reason": "notSet"}
    if not nas_url(settings.get("url")):
        return {"available": False, "reason": "notHttps"}
    if found is None:
        return {"available": False, "reason": "loading"}
    if found.get("error"):
        return {"available": False, "reason": found["error"]}
    alerts = sorted(found["alerts"], key=lambda a: -a["level"])
    return {"available": True, "pools": found["pools"], "alerts": alerts[:6], "alertCount": len(alerts),
            "worst": alerts[0]["level"] if alerts else -1, "host": found["host"], "version": found["version"]}


def truenas_error(error):
    if isinstance(error, PermissionError):
        return "key"
    if isinstance(error, ssl.SSLCertVerificationError):
        return "certificate"
    return "offline"


# --- camera images (97, 98) ---

class Snapshots:
    """JPEG bytes per id for image://snapshot/<id>, filled by background readers."""

    def __init__(self):
        self.images = {}
        self.lock = threading.Lock()

    def put(self, image_id, data):
        with self.lock:
            self.images[image_id] = data

    def get(self, image_id):
        with self.lock:
            return self.images.get(image_id)


SNAPSHOTS = Snapshots()


def make_snapshot_provider(store=SNAPSHOTS):
    from PySide6.QtGui import QImage
    from PySide6.QtQuick import QQuickImageProvider

    class Provider(QQuickImageProvider):
        def __init__(self):
            super().__init__(QQuickImageProvider.ImageType.Image)

        def requestImage(self, image_id, size, requested):
            data = store.get(image_id.split("?")[0])
            image = QImage.fromData(data) if data else QImage()
            if image.isNull():
                image = QImage(16, 9, QImage.Format.Format_RGB32)
                image.fill(0x18202a)
            if requested.width() > 0 and requested.height() > 0:
                from PySide6.QtCore import Qt
                image = image.scaled(requested.width(), requested.height(), Qt.AspectRatioMode.KeepAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation)
            if size is not None:
                size.setWidth(image.width())
                size.setHeight(image.height())
            return image
    return Provider()


def frigate_base(text):
    text = (text or "").strip().rstrip("/")
    if text and "://" not in text:
        text = "http://" + text
    parts = urllib.parse.urlsplit(text)
    return "%s://%s" % (parts.scheme, parts.netloc) if parts.scheme in ("http", "https") and parts.hostname else ""


def frigate_cameras(base, get=_get):
    config = json.loads(get(base + "/api/config")[0])
    return [name for name, camera in (config.get("cameras") or {}).items()
            if (camera or {}).get("enabled", True) and re.fullmatch(r"[\w-]{1,64}", name)]


def ha_cameras(text):
    return [e for e in re.split(r"[\s,]+", text or "") if re.fullmatch(r"camera\.[a-z0-9_]{1,200}", e)][:8]


def ha_image(ha_url, token, entity, get=_get):
    data, kind = get(ha_url.rstrip("/") + "/api/camera_proxy/" + entity, {"Authorization": "Bearer " + token})
    if not kind.startswith("image/"):
        raise ValueError("not an image")
    return data


def read_cameras(key, settings, ha, store=SNAPSHOTS, get=_get):
    """Fetches the latest image of every camera into store; returns [{id, name}] or {"error"}."""
    cameras = []
    base = frigate_base(settings.get("frigateUrl"))
    errors = 0
    if base:
        try:
            names = frigate_cameras(base, get)[:8]
        except Exception:
            names, errors = [], errors + 1
        for name in names:
            try:
                data = get("%s/api/%s/latest.jpg?h=480" % (base, name))[0]
                store.put("%s/%s" % (key, name), data)
                cameras.append({"id": "%s/%s" % (key, name), "name": name.replace("_", " ")})
            except Exception:
                errors += 1
    for entity in ha_cameras(settings.get("cameraEntities")):
        if not ha:
            errors += 1
            continue
        try:
            store.put("%s/%s" % (key, entity), ha_image(ha[0], ha[1], entity, get))
            cameras.append({"id": "%s/%s" % (key, entity), "name": ha[2].get(entity) or entity.split(".", 1)[1]})
        except Exception:
            errors += 1
    return {"cameras": cameras, "errors": errors, "at": time.time()}


def cameras_view(settings, found):
    if not frigate_base(settings.get("frigateUrl")) and not ha_cameras(settings.get("cameraEntities")):
        return {"available": False, "reason": "notSet"}
    if found is None:
        return {"available": False, "reason": "loading"}
    if not found["cameras"]:
        return {"available": False, "reason": "offline"}
    return {"available": True, "cameras": found["cameras"], "stamp": int(found["at"]), "errors": found["errors"]}


class Doorbell:
    """Notices a ring: a binary sensor that turns on, or an event entity whose time changes."""

    def __init__(self, clock=time.time):
        self.clock = clock
        self.first = True
        self.seen = None
        self.rang_at = 0

    def update(self, state):
        """state: the Home Assistant state of the doorbell entity. True when it just rang."""
        if not state:
            return False
        value = state.get("state")
        if (state.get("entity_id") or "").startswith("event."):
            stamp = value if value not in (None, "", "unknown", "unavailable") else None
        else:
            stamp = state.get("last_changed") or "on" if value == "on" else None
        if self.first:                         # what was there before the kiosk started isn't a ring
            self.first, self.seen = False, stamp
            return False
        if stamp and stamp != self.seen:
            self.seen, self.rang_at = stamp, self.clock()
            return True
        return False


def doorbell_view(settings, configured, rang_at, image, now=None):
    if not settings.get("doorbellEntity") or not ha_cameras(settings.get("cameraEntity")):
        return {"available": False, "reason": "notSet"}
    if not configured:
        return {"available": False, "reason": "noHomeAssistant"}
    now = time.time() if now is None else now
    showing = bool(rang_at) and now - rang_at < int(settings.get("showSeconds") or 90)
    return {"available": True, "ringing": showing, "rangAt": rang_at, "image": image or "",
            "stamp": int(now) if showing else int(rang_at)}
