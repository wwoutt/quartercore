# What the XENEON EDGE widgets 59-63 read and do
# Author: wwoutt (2026-12-23), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Ping to a game server (59), Discord voice (60), Twitch live channels (61), Steam
# achievements of the last game (62) and a countdown to a game's release (63). The
# online ones need the user's own keys; every reader says what's missing instead of failing.

import datetime
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path


def _get_json(url, headers=None, data=None, timeout=10):
    request = urllib.request.Request(url, data=data, headers=dict({"User-Agent": "Quartercore"}, **(headers or {})))
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode())


def _config_file(name):
    home = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return home / "Quartercore" / name


# --- ping (59) ---

def _ping_icmp(host, run=subprocess.run):
    try:
        result = run(["ping", "-c", "1", "-W", "2", "-n", host], capture_output=True, text=True, timeout=5,
                     stdin=subprocess.DEVNULL, env=dict(os.environ, LC_ALL="C"))
    except (OSError, subprocess.SubprocessError):
        return None
    found = re.search(r"time[=<]([\d.]+) ?ms", result.stdout)
    return float(found.group(1)) if found else None


def _ping_tcp(host, port, clock=time.monotonic):
    start = clock()
    try:
        with socket.create_connection((host, port), timeout=3):
            return (clock() - start) * 1000
    except OSError:
        return None


class Ping:
    """Round trip time to a host: ICMP through the ping program, or the time a TCP connection takes."""

    def __init__(self, icmp=_ping_icmp, tcp=_ping_tcp, which=shutil.which):
        self.icmp, self.tcp, self.which = icmp, tcp, which
        self.history = []
        self.target = None

    def read(self, host, port=0):
        host = (host or "").strip()
        if not host:
            return {"error": "noHost"}
        if (host, port) != self.target:
            self.target, self.history = (host, port), []
        if port:
            ms = self.tcp(host, port)
        elif self.which("ping"):
            ms = self.icmp(host)
        else:
            return {"error": "noPing"}
        self.history = (self.history + [ms])[-60:]
        return {"host": host, "port": port, "history": list(self.history)}


def ping_view(found):
    if found is None:
        return {"available": False, "reason": "loading"}
    if found.get("error"):
        return {"available": False, "reason": found["error"]}
    history = found["history"]
    answered = [ms for ms in history if ms is not None]
    view = {"available": True, "host": found["host"] + (":%d" % found["port"] if found["port"] else ""),
            "ms": "%.0f" % history[-1] if history[-1] is not None else "",
            "lost": round(100 * (len(history) - len(answered)) / len(history)),
            "values": [ms / max(answered) if ms is not None else 0 for ms in history] if answered else []}
    if answered:
        view["average"] = "%.0f" % (sum(answered) / len(answered))
        # Jitter: the mean change between answers that follow each other
        steps = [abs(a - b) for a, b in zip(answered, answered[1:])]
        view["jitter"] = "%.1f" % (sum(steps) / len(steps)) if steps else "0.0"
    return view


# --- Discord voice (60): the local RPC socket of the Discord app ---

def discord_sockets(runtime=None):
    runtime = Path(runtime or os.environ.get("XDG_RUNTIME_DIR") or "/run/user/%d" % os.getuid())
    places = [runtime, runtime / "app" / "com.discordapp.Discord", runtime / "snap.discord",
              runtime / ".flatpak" / "dev.vencord.Vesktop" / "xdg-run", runtime / "app" / "dev.vencord.Vesktop"]
    return [p / ("discord-ipc-%d" % n) for p in places for n in range(10) if (p / ("discord-ipc-%d" % n)).exists()]


class DiscordError(Exception):
    pass


class Discord:
    """Voice channel and mute through Discord's RPC. Discord only lets apps of your own use the
    voice scopes, so the user makes an app in the Discord Developer Portal and enters its
    client ID and secret. The first time, Discord asks in its own window to allow it; the token
    is kept in ~/.config/Quartercore/discord-token.json (only readable by the user)."""

    SCOPES = ["rpc", "rpc.voice.read", "rpc.voice.write"]
    TOKEN_URL = "https://discord.com/api/oauth2/token"

    def __init__(self, sockets=discord_sockets, post=None, token_file=None, clock=time.time):
        self.sockets = sockets
        self.post = post or (lambda url, form: _get_json(url, {"Content-Type": "application/x-www-form-urlencoded"},
                                                         urllib.parse.urlencode(form).encode()))
        self.token_file = Path(token_file or _config_file("discord-token.json"))
        self.clock = clock
        self.lock = threading.Lock()
        self.conn = None
        self.client = None

    # framing: little-endian opcode and length, then JSON
    def _send(self, op, payload):
        body = json.dumps(payload).encode()
        self.conn.sendall(struct.pack("<II", op, len(body)) + body)

    def _receive(self):
        def exactly(n):
            data = b""
            while len(data) < n:
                part = self.conn.recv(n - len(data))
                if not part:
                    raise DiscordError("closed")
                data += part
            return data
        op, length = struct.unpack("<II", exactly(8))
        return op, json.loads(exactly(length).decode())

    def _command(self, cmd, args=None, timeout=10):
        nonce = str(uuid.uuid4())
        self._send(1, {"cmd": cmd, "args": args or {}, "nonce": nonce})
        self.conn.settimeout(timeout)
        while True:
            op, message = self._receive()
            if op == 2:
                raise DiscordError("closed")
            if message.get("nonce") != nonce:
                continue    # an event, not our answer
            if message.get("evt") == "ERROR":
                raise DiscordError(str((message.get("data") or {}).get("message") or "error"))
            return message.get("data") or {}

    def _load_token(self):
        try:
            return json.loads(self.token_file.read_text())
        except (OSError, ValueError):
            return {}

    def _save_token(self, client_id, answer):
        token = {"clientId": client_id, "access": answer["access_token"], "refresh": answer.get("refresh_token", ""),
                 "expires": self.clock() + int(answer.get("expires_in") or 0)}
        self.token_file.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.token_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump(token, f)
        return token

    def _token(self, client_id, secret):
        token = self._load_token()
        if token.get("clientId") == client_id and token.get("access"):
            if token["expires"] > self.clock() + 3600:
                return token["access"]
            if token.get("refresh"):
                try:
                    return self._save_token(client_id, self.post(self.TOKEN_URL, {
                        "client_id": client_id, "client_secret": secret, "grant_type": "refresh_token",
                        "refresh_token": token["refresh"]}))["access"]
                except (urllib.error.URLError, OSError, ValueError, KeyError):
                    pass
        # Discord shows its own "allow" window; the user has two minutes
        code = self._command("AUTHORIZE", {"client_id": client_id, "scopes": self.SCOPES}, timeout=120)["code"]
        try:
            answer = self.post(self.TOKEN_URL, {"client_id": client_id, "client_secret": secret,
                                                "grant_type": "authorization_code", "code": code})
        except urllib.error.HTTPError as error:
            raise DiscordError("badSecret" if error.code in (400, 401) else "network")
        except (urllib.error.URLError, OSError, ValueError):
            raise DiscordError("network")
        return self._save_token(client_id, answer)["access"]

    def _connect(self, client_id, secret):
        paths = self.sockets()
        if not paths:
            raise DiscordError("notRunning")
        conn = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        conn.settimeout(5)
        try:
            conn.connect(str(paths[0]))
        except OSError:
            conn.close()
            raise DiscordError("notRunning")
        self.conn, self.client = conn, client_id
        try:
            self._send(0, {"v": 1, "client_id": client_id})
            op, message = self._receive()
            if op == 2 or message.get("evt") != "READY":
                raise DiscordError("badClient")
            access = self._token(client_id, secret)
            try:
                self._command("AUTHENTICATE", {"access_token": access})
            except DiscordError:
                # The token was refused (taken back in Discord): forget it and ask again next time
                self.token_file.unlink(missing_ok=True)
                raise DiscordError("denied")
        except Exception:
            self.close()
            raise

    def close(self):
        if self.conn:
            self.conn.close()
        self.conn = None

    def _ensure(self, client_id, secret):
        if self.conn is None or self.client != client_id:
            self.close()
            self._connect(client_id, secret)

    def read(self, client_id, secret):
        if not client_id or not secret:
            return {"error": "noClient"}
        with self.lock:
            try:
                self._ensure(client_id, secret)
                channel = self._command("GET_SELECTED_VOICE_CHANNEL")
                settings = self._command("GET_VOICE_SETTINGS")
            except DiscordError as error:
                self.close()
                reason = str(error)
                return {"error": reason if reason in ("notRunning", "badClient", "badSecret", "network", "denied")
                        else "denied" if "authoriz" in reason.lower() else "notRunning"}
            except (OSError, ValueError, KeyError, struct.error):
                self.close()
                return {"error": "notRunning"}
        people = []
        for state in (channel or {}).get("voice_states") or []:
            voice = state.get("voice_state") or {}
            people.append({"name": state.get("nick") or (state.get("user") or {}).get("username") or "?",
                           "muted": bool(voice.get("mute") or voice.get("self_mute")),
                           "deaf": bool(voice.get("deaf") or voice.get("self_deaf"))})
        return {"channel": (channel or {}).get("name") or "", "people": people,
                "mute": bool(settings.get("mute")), "deaf": bool(settings.get("deaf"))}

    def set_voice(self, client_id, secret, **changes):
        with self.lock:
            try:
                self._ensure(client_id, secret)
                self._command("SET_VOICE_SETTINGS", changes)
                return True
            except (DiscordError, OSError, ValueError, KeyError, struct.error):
                self.close()
                return False


def discord_view(found):
    if found is None:
        return {"available": False, "reason": "loading"}
    if found.get("error"):
        return {"available": False, "reason": found["error"]}
    return dict(found, available=True, inChannel=bool(found["channel"]))


# --- Twitch (61) ---

class Twitch:
    """Live channels through the Twitch API, with an app token from the user's own client ID and secret."""

    def __init__(self, fetch=_get_json, clock=time.time):
        self.fetch, self.clock = fetch, clock
        self.token = None

    def _app_token(self, client_id, secret):
        if self.token and self.token[0] == client_id and self.token[2] > self.clock() + 60:
            return self.token[1]
        form = urllib.parse.urlencode({"client_id": client_id, "client_secret": secret,
                                       "grant_type": "client_credentials"}).encode()
        answer = self.fetch("https://id.twitch.tv/oauth2/token", None, form)
        self.token = (client_id, answer["access_token"], self.clock() + int(answer.get("expires_in") or 3600))
        return self.token[1]

    def read(self, client_id, secret, channels):
        logins = [c.lower() for c in re.split(r"[\s,]+", channels or "") if re.fullmatch(r"\w{1,25}", c)][:100]
        if not client_id or not secret:
            return {"error": "noClient"}
        if not logins:
            return {"error": "noChannels"}
        try:
            token = self._app_token(client_id, secret)
            query = urllib.parse.urlencode([("user_login", c) for c in logins] + [("first", 100)])
            answer = self.fetch("https://api.twitch.tv/helix/streams?" + query,
                                {"Client-Id": client_id, "Authorization": "Bearer " + token})
        except urllib.error.HTTPError as error:
            self.token = None
            return {"error": "badClient" if error.code in (400, 401, 403) else "network"}
        except (urllib.error.URLError, OSError, ValueError, KeyError):
            return {"error": "network"}
        live = [{"login": s.get("user_login") or "", "name": s.get("user_name") or s.get("user_login") or "?",
                 "game": s.get("game_name") or "", "title": s.get("title") or "",
                 "viewers": int(s.get("viewer_count") or 0)} for s in answer.get("data") or []]
        return {"live": sorted(live, key=lambda s: -s["viewers"]), "channels": len(logins)}


def twitch_view(found):
    if found is None:
        return {"available": False, "reason": "loading"}
    if found.get("error"):
        return {"available": False, "reason": found["error"]}
    return {"available": True, "live": found["live"], "channels": found["channels"]}


# --- Steam achievements (62) ---

class Achievements:
    """Achievements of one game from the Steam Web API (the user's own key; the profile must be public)."""

    def __init__(self, fetch=_get_json):
        self.fetch = fetch

    def read(self, key, steam_id, app, name=""):
        if not key:
            return {"error": "noKey"}
        if not steam_id:
            return {"error": "noId"}
        if not app:
            return {"error": "noGame"}
        query = urllib.parse.urlencode({"key": key, "steamid": steam_id, "appid": app, "l": "english"})
        try:
            stats = self.fetch("https://api.steampowered.com/ISteamUserStats/GetPlayerAchievements/v1/?" + query)
        except urllib.error.HTTPError as error:
            try:
                message = json.loads(error.read().decode()).get("playerstats", {}).get("error", "")
            except (ValueError, OSError, AttributeError):
                message = ""
            if "no stats" in message.lower():
                return {"error": "noStats", "name": name}
            return {"error": "private" if "not public" in message.lower() else "badKey" if error.code == 403
                    else "noStats" if error.code == 400 else "network", "name": name}
        except (urllib.error.URLError, OSError, ValueError):
            return {"error": "network"}
        player = stats.get("playerstats") or {}
        items = player.get("achievements") or []
        if not items:
            return {"error": "noStats", "name": name or player.get("gameName") or ""}
        got = sorted((a for a in items if a.get("achieved")), key=lambda a: -int(a.get("unlocktime") or 0))
        return {"name": name or player.get("gameName") or "", "done": len(got), "total": len(items),
                "recent": [{"name": a.get("name") or a.get("apiname") or "?", "when": int(a.get("unlocktime") or 0)}
                           for a in got[:5]]}


def achievements_view(found, clock=time.time):
    if found is None:
        return {"available": False, "reason": "loading"}
    if found.get("error"):
        return {"available": False, "reason": found["error"], "name": found.get("name", "")}
    return {"available": True, "name": found["name"], "done": found["done"], "total": found["total"],
            "fraction": found["done"] / found["total"],
            "recent": [{"name": a["name"], "date": time.strftime("%d-%m-%Y", time.localtime(a["when"]))
                        if a["when"] else ""} for a in found["recent"]]}


# --- release countdown (63) ---

MONTHS = {m: n for n, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov",
                                      "dec"), 1)}


def parse_release(text):
    """A day from "2027-03-12", "12 Mar, 2027" or "March 12, 2027" (Steam's English dates).
    Month names are matched here, not by strptime, which follows the user's locale."""
    text = (text or "").strip()
    try:
        return datetime.date.fromisoformat(text)
    except ValueError:
        pass
    found = re.fullmatch(r"(\d{1,2}) ([A-Za-z]+)\.?,? (\d{4})|([A-Za-z]+)\.? (\d{1,2}),? (\d{4})", text)
    if not found:
        return None
    day, month, year = (found.group(1), found.group(2), found.group(3)) if found.group(1) else \
        (found.group(5), found.group(4), found.group(6))
    try:
        return datetime.date(int(year), MONTHS[month[:3].lower()], int(day))
    except (KeyError, ValueError):
        return None


class SteamRelease:
    """Name and release date of a Steam game from the public store API (no key needed)."""

    def __init__(self, fetch=_get_json):
        self.fetch = fetch

    def read(self, app):
        try:
            answer = self.fetch("https://store.steampowered.com/api/appdetails?" +
                                urllib.parse.urlencode({"appids": app, "l": "english", "cc": "us"}))
        except (urllib.error.URLError, OSError, ValueError):
            return {"error": "network"}
        entry = answer.get(str(app)) or {}
        if not entry.get("success"):
            return {"error": "noApp"}
        data = entry.get("data") or {}
        release = data.get("release_date") or {}
        return {"name": data.get("name") or "", "date": release.get("date") or "",
                "comingSoon": bool(release.get("coming_soon"))}


def countdown_view(settings, found, today=None):
    """From the widget's own date, or else the Steam store date when that is a real day."""
    today = today or datetime.date.today()
    name = (settings.get("gameName") or "").strip() or (found or {}).get("name") or ""
    day = parse_release(settings.get("releaseDate") or "")
    text = ""
    if day is None and found and not found.get("error"):
        day = parse_release(found["date"])
        text = found["date"]
    if day is None:
        if found and found.get("error") and settings.get("appId"):
            return {"available": False, "reason": found["error"], "name": name}
        if found is None and settings.get("appId"):
            return {"available": False, "reason": "loading", "name": name}
        if text:    # "Q1 2027", "Coming soon": no day to count to
            return {"available": True, "name": name, "known": False, "text": text}
        return {"available": False, "reason": "noDate", "name": name}
    days = (day - today).days
    return {"available": True, "name": name, "known": True, "days": max(0, days), "out": days <= 0,
            "date": day.strftime("%d-%m-%Y")}
