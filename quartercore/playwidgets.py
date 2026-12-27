# What the XENEON EDGE widgets 54-58 read, do and show
# Author: wwoutt (2026-12-23), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Steam launcher (54), Steam friends (55), power profile (56), game mode (57) and the
# record/replay buttons for OBS or gpu-screen-recorder (58). Every reader returns None
# when this computer doesn't have the source, so the widget can say so.

import base64
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, QUrl, Signal

from .gamewidgets import app_name, playtimes, steam_root


# --- Steam launcher (54) ---

def installed_games(root):
    """{app id: name} of the games installed in every Steam library."""
    libraries = [Path(root)]
    text = (Path(root) / "steamapps" / "libraryfolders.vdf")
    try:
        libraries += [Path(p) for p in re.findall(r'"path"\s*"([^"]+)"', text.read_text(errors="replace"))]
    except OSError:
        pass
    games = {}
    for library in dict.fromkeys(libraries):
        for manifest in (library / "steamapps").glob("appmanifest_*.acf"):
            try:
                body = manifest.read_text(errors="replace")
            except OSError:
                continue
            app = re.search(r'"appid"\s*"(\d+)"', body)
            name = re.search(r'"name"\s*"([^"]+)"', body)
            # Steam's own runtimes and Proton are apps too, but not games to start
            if app and name and not re.match(r"(Proton|Steam Linux Runtime|Steamworks Common)", name.group(1)):
                games[int(app.group(1))] = name.group(1)
    return games


def launcher_view(root, count=6):
    if root is None:
        return {"available": False, "reason": "noSteam"}
    games = installed_games(root)
    if not games:
        return {"available": False, "reason": "noGames"}
    times = playtimes(root)
    order = sorted(games, key=lambda a: (-times.get(a, (0, 0))[1], games[a].lower()))
    return {"available": True, "games": [{"app": a, "name": games[a]} for a in order[:count]]}


def launch_url(app):
    return QUrl("steam://rungameid/%d" % int(app))


# --- Steam friends (55) ---

STEAM_ID_BASE = 76561197960265728
STATES = {1: "online", 2: "busy", 3: "away", 4: "snooze", 5: "online", 6: "online"}


def own_steam_id(root):
    """The 64-bit id of the Steam user that played last, from the userdata folder name."""
    if root is None:
        return ""
    newest, account = 0, ""
    for config in Path(root).glob("userdata/*/config/localconfig.vdf"):
        try:
            changed = config.stat().st_mtime
        except OSError:
            continue
        if changed > newest and config.parent.parent.name.isdigit():
            newest, account = changed, config.parent.parent.name
    return str(STEAM_ID_BASE + int(account)) if account else ""


def _get_json(url, timeout=10):
    request = urllib.request.Request(url, headers={"User-Agent": "Quartercore"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode())


class SteamFriends:
    """Friends that are online, from the Steam Web API (needs the user's own API key)."""

    API = "https://api.steampowered.com"

    def __init__(self, fetch=_get_json):
        self.fetch = fetch

    def read(self, key, steam_id):
        if not key:
            return {"error": "noKey"}
        if not steam_id:
            return {"error": "noId"}
        query = urllib.parse.urlencode({"key": key, "steamid": steam_id, "relationship": "friend"})
        try:
            friends = self.fetch("%s/ISteamUser/GetFriendList/v1/?%s" % (self.API, query))
            ids = [f["steamid"] for f in (friends.get("friendslist") or {}).get("friends", [])][:100]
            if not ids:
                return {"friends": []}
            query = urllib.parse.urlencode({"key": key, "steamids": ",".join(ids)})
            players = self.fetch("%s/ISteamUser/GetPlayerSummaries/v2/?%s" % (self.API, query))
        except urllib.error.HTTPError as error:
            # 401: the friend list is private; 403: the key is wrong
            return {"error": "private" if error.code == 401 else "badKey" if error.code == 403 else "network"}
        except (urllib.error.URLError, OSError, ValueError):
            return {"error": "network"}
        found = []
        for p in (players.get("response") or {}).get("players", []):
            state = int(p.get("personastate") or 0)
            if state == 0:
                continue
            found.append({"name": p.get("personaname") or "?", "state": STATES.get(state, "online"),
                          "game": p.get("gameextrainfo") or ""})
        return {"friends": found}


def friends_view(found, show="all"):
    """show: all friends, "online" ones or the ones "playing" a game."""
    if found is None:
        return {"available": False, "reason": "loading"}
    if found.get("error"):
        return {"available": False, "reason": found["error"]}
    friends = sorted(found["friends"], key=lambda f: (not f["game"], f["state"] != "online", f["name"].lower()))
    if show == "online":
        friends = [f for f in friends if f["game"] or f["state"] != "offline"]
    elif show == "playing":
        friends = [f for f in friends if f["game"]]
    return {"available": True, "friends": friends, "playing": sum(1 for f in friends if f["game"])}


# --- power profile (56) ---

PROFILE_SERVICES = (("org.freedesktop.UPower.PowerProfiles", "/org/freedesktop/UPower/PowerProfiles"),
                    ("net.hadess.PowerProfiles", "/net/hadess/PowerProfiles"))


def _busctl(*args):
    try:
        result = subprocess.run(["busctl", "--system", "--json=short"] + list(args), capture_output=True, text=True,
                                timeout=5, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    try:
        return json.loads(result.stdout) if result.stdout.strip() else {}
    except ValueError:
        return None


def _plain(value):
    if isinstance(value, dict) and "type" in value and "data" in value:
        return _plain(value["data"])
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_plain(v) for v in value]
    return value


class PowerProfiles:
    """power-profiles-daemon (or tuned-ppd) on the system bus: no root needed for the active user."""

    def __init__(self, call=_busctl, which=shutil.which):
        self.call = call if which("busctl") else (lambda *a: None)
        self.service = None

    def _find(self):
        for name, path in PROFILE_SERVICES:
            if self.call("get-property", name, path, name, "ActiveProfile") is not None:
                return name, path
        return None

    def read(self):
        """{"active", "profiles"} or None."""
        self.service = self.service or self._find()
        if not self.service:
            return None
        name, path = self.service
        active = self.call("get-property", name, path, name, "ActiveProfile")
        profiles = self.call("get-property", name, path, name, "Profiles")
        if active is None:
            self.service = None
            return None
        return {"active": _plain(active), "profiles": [p.get("Profile") for p in _plain(profiles) or [] if p.get("Profile")]}

    def set(self, profile):
        self.service = self.service or self._find()
        if not self.service or profile not in ("power-saver", "balanced", "performance"):
            return False
        name, path = self.service
        return self.call("set-property", name, path, name, "ActiveProfile", "s", profile) is not None


def profile_view(found):
    if found is None:
        return {"available": False}
    order = ["power-saver", "balanced", "performance"]
    profiles = sorted(found["profiles"] or order, key=lambda p: order.index(p) if p in order else 9)
    return {"available": True, "active": found["active"], "profiles": profiles}


# --- game mode (57) ---

class DoNotDisturb:
    """Holds a notification inhibition (Do Not Disturb) through the desktop's notification service.

    The inhibition ends by itself when Quartercore stops, so it can never stay on by accident."""

    def __init__(self):
        self.cookie = None
        try:
            from PySide6.QtDBus import QDBusConnection, QDBusInterface
            self.bus = QDBusConnection.sessionBus()
            self.interface = QDBusInterface("org.freedesktop.Notifications", "/org/freedesktop/Notifications",
                                            "org.freedesktop.Notifications", self.bus)
        except ImportError:
            self.interface = None

    @property
    def present(self):
        return self.interface is not None and self.interface.isValid()

    def inhibit(self):
        if not self.present or self.cookie is not None:
            return self.cookie is not None
        reply = self.interface.call("Inhibit", "Quartercore", "Game mode", {})
        arguments = reply.arguments() if reply else []
        if arguments and isinstance(arguments[0], int):
            self.cookie = arguments[0]
        return self.cookie is not None

    def release(self):
        if self.present and self.cookie is not None:
            self.interface.call("UnInhibit", self.cookie)
        self.cookie = None


def game_mode_view(on, dnd_present, power, settings):
    parts = []
    if dnd_present:
        parts.append("dnd")
    if power is not None:
        parts.append("power")
    if settings.get("fanProfile"):
        parts.append("fans")
    return {"available": bool(parts), "on": bool(on), "parts": parts, "fanProfile": settings.get("fanProfile") or ""}


# --- recording (58): OBS through obs-websocket 5, else gpu-screen-recorder ---

def obs_auth(password, salt, challenge):
    secret = base64.b64encode(hashlib.sha256((password + salt).encode()).digest()).decode()
    return base64.b64encode(hashlib.sha256((secret + challenge).encode()).digest()).decode()


class Obs(QObject):
    """A small obs-websocket 5 client: recording and replay buffer state, and the buttons."""

    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        from PySide6.QtWebSockets import QWebSocket
        self.socket = QWebSocket()
        self.socket.textMessageReceived.connect(self._message)
        self.socket.disconnected.connect(self._lost)
        self.url, self.password = "", ""
        self.ready = False
        self.error = ""
        self.recording = False
        self.replay = False
        self._id = 0

    def connect_to(self, url, password):
        """Connects when not connected (again); called every few seconds while the widget shows."""
        from PySide6.QtNetwork import QAbstractSocket
        if (url, password) != (self.url, self.password):
            self.url, self.password = url, password
            self.socket.abort()
            self.ready = False
        if self.socket.state() == QAbstractSocket.SocketState.UnconnectedState:
            self.socket.open(QUrl(url))

    def close(self):
        self.socket.abort()
        self.ready = False

    def _lost(self):
        if self.ready:
            self.ready = False
            self.changed.emit()

    def _send(self, op, data):
        self.socket.sendTextMessage(json.dumps({"op": op, "d": data}))

    def request(self, kind):
        if self.ready:
            self._id += 1
            self._send(6, {"requestType": kind, "requestId": "%s-%d" % (kind, self._id)})

    def _message(self, text):
        try:
            message = json.loads(text)
        except ValueError:
            return
        op, d = message.get("op"), message.get("d") or {}
        if op == 0:     # Hello
            identify = {"rpcVersion": 1, "eventSubscriptions": 64}      # 64: output events
            auth = d.get("authentication")
            if auth:
                if not self.password:
                    self.error = "password"
                    self.changed.emit()
                    self.socket.abort()
                    return
                identify["authentication"] = obs_auth(self.password, auth["salt"], auth["challenge"])
            self._send(1, identify)
        elif op == 2:   # Identified
            self.ready, self.error = True, ""
            self.request("GetRecordStatus")
            self.request("GetReplayBufferStatus")
            self.changed.emit()
        elif op == 7:   # request answered
            kind, data = d.get("requestType"), d.get("responseData") or {}
            if kind == "GetRecordStatus":
                self.recording = bool(data.get("outputActive"))
            elif kind == "GetReplayBufferStatus":
                self.replay = bool(data.get("outputActive"))
            self.changed.emit()
        elif op == 5:   # event
            kind, data = d.get("eventType"), d.get("eventData") or {}
            if kind == "RecordStateChanged":
                self.recording = bool(data.get("outputActive"))
            elif kind == "ReplayBufferStateChanged":
                self.replay = bool(data.get("outputActive"))
            self.changed.emit()


def screen_recorder_pids(proc="/proc"):
    """Processes of gpu-screen-recorder (its name is cut to 15 characters by the kernel)."""
    pids = []
    try:
        entries = [p for p in os.listdir(proc) if p.isdigit()]
    except OSError:
        return pids
    for pid in entries:
        try:
            with open(os.path.join(proc, pid, "comm")) as f:
                if f.read().strip() == "gpu-screen-reco":
                    pids.append(int(pid))
        except OSError:
            continue
    return pids


def save_screen_recorder_replay(pids, kill=os.kill):
    """gpu-screen-recorder saves its replay on SIGUSR1."""
    done = 0
    for pid in pids:
        try:
            kill(pid, signal.SIGUSR1)
            done += 1
        except OSError:
            continue
    return done > 0


def recorder_view(obs_ready, obs_error, recording, replay, gsr_running):
    if obs_ready:
        return {"available": True, "tool": "obs", "recording": recording, "replay": replay}
    if gsr_running:
        return {"available": True, "tool": "gsr", "recording": False, "replay": True}
    return {"available": False, "reason": "password" if obs_error == "password" else "none"}
