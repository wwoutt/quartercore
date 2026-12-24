# What the XENEON EDGE widgets 84-88 read and play
# Author: wwoutt (2026-12-24), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Music spectrum (84), lyrics of the playing song (85), Spotify playlists as buttons (86),
# internet radio (87) and podcasts with their progress (88).
#
# The spectrum reads what the computer plays from the monitor of the default output, with
# parec (PipeWire and PulseAudio) or pw-record; the sound stays on this computer. Lyrics come
# from LRCLIB (lrclib.net, free, no account): it gets the artist, title, album and length of
# the song. Radio and podcasts play in Quartercore itself (Qt Multimedia).

import cmath
import json
import math
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

USER_AGENT = "Quartercore (https://github.com/wwoutt/quartercore)"
MAX_FEED = 8 * 1024 * 1024


def _get(url, timeout=10, limit=MAX_FEED):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read(limit + 1)[:limit]


# --- spectrum (84) ---

RATE = 16000
SIZE = 512


def fft(values):
    """Radix-2 FFT of a list whose length is a power of two (no numpy needed)."""
    n = len(values)
    out = [complex(v) for v in values]
    j = 0
    for i in range(1, n):                                  # bit-reversed order
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j |= bit
        if i < j:
            out[i], out[j] = out[j], out[i]
    size = 2
    while size <= n:
        step = cmath.exp(-2j * math.pi / size)
        half = size // 2
        for start in range(0, n, size):
            w = 1
            for k in range(start, start + half):
                t = w * out[k + half]
                out[k + half] = out[k] - t
                out[k] += t
                w *= step
        size *= 2
    return out


WINDOW = [0.5 - 0.5 * math.cos(2 * math.pi * i / (SIZE - 1)) for i in range(SIZE)]


def band_edges(bars, rate=RATE, size=SIZE, low=40.0):
    """FFT bin ranges for bars spread on a log scale from low Hz to half the rate."""
    high = rate / 2
    edges = []
    for b in range(bars + 1):
        f = low * (high / low) ** (b / bars)
        edges.append(max(1, min(size // 2, int(round(f * size / rate)))))
    return [(edges[b], max(edges[b] + 1, edges[b + 1])) for b in range(bars)]


def spectrum(samples, bars):
    """Bar heights 0-1 from SIZE signed 16-bit samples."""
    if len(samples) < SIZE:
        return [0.0] * bars
    spec = fft([s / 32768.0 * w for s, w in zip(samples[-SIZE:], WINDOW)])
    out = []
    for start, end in band_edges(bars):
        power = max(abs(spec[i]) for i in range(start, min(end, SIZE // 2)))
        db = 20 * math.log10(power / (SIZE / 4) + 1e-9)    # 0 dB: a full-scale sine
        out.append(round(max(0.0, min(1.0, (db + 60) / 60)), 3))
    return out


def capture_command(which=shutil.which):
    """A command that writes what the default output plays as raw s16 mono at RATE."""
    if which("parec"):
        return ["parec", "--device=@DEFAULT_MONITOR@", "--raw", "--format=s16le", "--rate=%d" % RATE,
                "--channels=1", "--latency-msec=30"]
    if which("pw-record"):
        return ["pw-record", "-P", "stream.capture.sink=true", "--rate", str(RATE), "--channels", "1",
                "--format", "s16", "-"]
    return None


class Capture:
    """Keeps the last SIZE samples of the playing sound, while started."""

    def __init__(self, which=shutil.which, popen=subprocess.Popen):
        self.command = capture_command(which)
        self.popen = popen
        self.process = None
        self.samples = []
        self.lock = threading.Lock()
        self.last = 0.0

    @property
    def present(self):
        return self.command is not None

    @property
    def running(self):
        return self.process is not None

    def start(self):
        if self.process or not self.command:
            return
        try:
            self.process = self.popen(self.command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                      stdin=subprocess.DEVNULL)
        except OSError:
            self.command = None
            return
        threading.Thread(target=self._read, args=(self.process,), daemon=True).start()

    def _read(self, process):
        while True:
            chunk = process.stdout.read(SIZE)
            if not chunk:
                break
            values = [int.from_bytes(chunk[i:i + 2], "little", signed=True) for i in range(0, len(chunk) - 1, 2)]
            with self.lock:
                self.samples = (self.samples + values)[-SIZE:]
                self.last = time.monotonic()
        if self.process is process:
            self.process = None

    def stop(self):
        process, self.process = self.process, None
        if process:
            process.terminate()
        with self.lock:
            self.samples = []

    def bars(self, count):
        with self.lock:
            samples = list(self.samples)
            fresh = time.monotonic() - self.last < 1
        return spectrum(samples, count) if fresh else [0.0] * count


# --- lyrics (85) ---

LRC_LINE = re.compile(r"\[(\d+):(\d+(?:\.\d+)?)\]")


def parse_lrc(text):
    """Synced lyrics "[mm:ss.xx] line" -> [{time, text}] sorted on time."""
    lines = []
    for row in (text or "").splitlines():
        stamps = LRC_LINE.findall(row)
        words = LRC_LINE.sub("", row).strip()
        for minutes, seconds in stamps:
            lines.append({"time": round(int(minutes) * 60 + float(seconds), 2), "text": words})
    return sorted(lines, key=lambda line: line["time"])


def track_key(playing):
    if not playing or not playing.get("title"):
        return None
    return (", ".join(playing.get("artists") or []), playing["title"], playing.get("album") or "",
            round(playing.get("length") or 0))


def fetch_lyrics(key, get=_get):
    """LRCLIB: the exact song first, then a search; {"synced": [...], "plain": str} or {} when not found.

    Network errors are raised, so the widget can tell "no internet" from "no lyrics"."""
    artist, title, album, length = key
    query = {"artist_name": artist, "track_name": title}
    if album:
        query["album_name"] = album
    if length:
        query["duration"] = length
    found = None
    try:
        found = json.loads(get("https://lrclib.net/api/get?" + urllib.parse.urlencode(query), limit=2 << 20))
    except urllib.error.HTTPError as error:      # 404 when LRCLIB doesn't have this exact song
        if error.code != 404:
            raise
        found = None
    except ValueError:
        found = None
    if not isinstance(found, dict) or not (found.get("syncedLyrics") or found.get("plainLyrics")
                                           or found.get("instrumental")):
        try:
            rows = json.loads(get("https://lrclib.net/api/search?" + urllib.parse.urlencode(
                {"track_name": title, "artist_name": artist}), limit=4 << 20))
        except ValueError:
            rows = []
        if not isinstance(rows, list):
            rows = []
        found = next((r for r in rows if isinstance(r, dict) and r.get("syncedLyrics")), None) or \
            next((r for r in rows if isinstance(r, dict) and r.get("plainLyrics")), None)
    if not found:
        return {}
    if found.get("instrumental"):
        return {"instrumental": True}
    return {"synced": parse_lrc(found.get("syncedLyrics")), "plain": found.get("plainLyrics") or ""}


def lyrics_view(playing, found, error=None):
    if not playing or not playing.get("title"):
        return {"available": False, "reason": "nothing"}
    if error:
        return {"available": False, "reason": "offline"}
    if found is None:
        return {"available": False, "reason": "loading"}
    if found.get("instrumental"):
        return {"available": False, "reason": "instrumental"}
    if not found.get("synced") and not found.get("plain"):
        return {"available": False, "reason": "notFound"}
    return {"available": True, "title": playing["title"], "artist": ", ".join(playing.get("artists") or []),
            "synced": found.get("synced") or [],
            "plain": [] if found.get("synced") else found.get("plain", "").splitlines(),
            "position": playing.get("position") or 0, "playing": bool(playing.get("playing")),
            "at": time.time()}


# --- Spotify (86) ---

SPOTIFY_KINDS = ("playlist", "album", "artist", "track", "show", "episode")
SPOTIFY_URL = re.compile(r"https?://open\.spotify\.com/(?:intl-\w+/)?(%s)/([A-Za-z0-9]{10,40})" % "|".join(SPOTIFY_KINDS))
SPOTIFY_URI = re.compile(r"spotify:(%s):([A-Za-z0-9]{10,40})" % "|".join(SPOTIFY_KINDS))


def spotify_uri(text):
    """A Spotify link or URI -> "spotify:playlist:ID", or None."""
    text = (text or "").strip()
    found = SPOTIFY_URI.fullmatch(text) or SPOTIFY_URL.match(text)
    return "spotify:%s:%s" % (found.group(1), found.group(2)) if found else None


def parse_named(text, check, count=16):
    """ "Name=value | Name=value" -> [{name, value, ok}], at most count."""
    rows = []
    for part in (text or "").split("|"):
        name, sep, value = part.partition("=")
        if not sep:
            continue
        value = value.strip()
        checked = check(value)
        rows.append({"name": name.strip() or value, "value": checked or value, "ok": checked is not None})
        if len(rows) == count:
            break
    return rows


def spotify_view(settings, running):
    buttons = parse_named(settings.get("playlists"), spotify_uri)
    if not buttons:
        return {"available": False, "reason": "noPlaylists"}
    return {"available": True, "running": running,
            "buttons": [{"name": b["name"], "ok": b["ok"]} for b in buttons]}


def spotify_web(uri):
    _, kind, item = uri.split(":")
    return "https://open.spotify.com/%s/%s" % (kind, item)


# --- radio (87) and podcasts (88) ---

def stream_url(text):
    text = (text or "").strip()
    return text if re.fullmatch(r"https?://[^\s\"'<>]{3,2000}", text) else None


def radio_view(settings, player):
    stations = parse_named(settings.get("stations"), stream_url, count=24)
    if not stations:
        return {"available": False, "reason": "noStations"}
    if not player.get("present"):
        return {"available": False, "reason": "noPlayer"}
    return {"available": True, "stations": [{"name": s["name"], "ok": s["ok"], "url": s["value"] if s["ok"] else "",
                                            "playing": player.get("kind") == "radio" and player.get("url") == s["value"]}
                                           for s in stations],
            "buffering": player.get("buffering"), "error": player.get("error") or "",
            "volume": player.get("volume", 80)}


ITUNES = "{http://www.itunes.com/dtds/podcast-1.0.dtd}"


def parse_duration(text):
    """itunes:duration as seconds: "3600", "59:30" or "1:02:03"."""
    parts = (text or "").strip().split(":")
    try:
        values = [int(float(p)) for p in parts]
    except ValueError:
        return 0
    seconds = 0
    for value in values[-3:]:
        seconds = seconds * 60 + value
    return seconds


def parse_feed(data, count=10):
    """RSS of a podcast -> {"title", "image", "episodes": [{title, url, date, duration}]}, newest first."""
    root = ET.fromstring(data)
    channel = root.find("channel")
    if channel is None:
        raise ValueError("not a podcast feed")
    image = channel.find(ITUNES + "image")
    show = {"title": (channel.findtext("title") or "").strip(),
            "image": image.get("href") if image is not None else (channel.findtext("image/url") or ""),
            "episodes": []}
    for item in channel.findall("item"):
        enclosure = item.find("enclosure")
        url = stream_url(enclosure.get("url")) if enclosure is not None else None
        if not url:
            continue
        try:
            date = parsedate_to_datetime(item.findtext("pubDate") or "").timestamp()
        except (TypeError, ValueError):
            date = 0
        show["episodes"].append({"title": (item.findtext("title") or "").strip(), "url": url, "date": date,
                                 "duration": parse_duration(item.findtext(ITUNES + "duration"))})
    show["episodes"].sort(key=lambda e: -e["date"])
    show["episodes"] = show["episodes"][:count]
    return show


def fetch_feeds(urls, count, get=_get):
    shows, errors = [], 0
    for url in urls:
        try:
            shows.append(parse_feed(get(url, timeout=15), count))
        except Exception:
            errors += 1
    return {"shows": shows, "errors": errors}


def feed_urls(text):
    return [u for u in (stream_url(p) for p in re.split(r"[\s,|]+", text or "")) if u][:8]


class Progress:
    """Where each podcast episode was left, in progress.json next to the settings."""

    def __init__(self, path=None):
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
        self.path = Path(path) if path else base / "quartercore" / "podcast-progress.json"
        try:
            self.data = json.loads(self.path.read_text())
            if not isinstance(self.data, dict):
                self.data = {}
        except (OSError, ValueError):
            self.data = {}

    def get(self, url):
        entry = self.data.get(url) or {}
        return entry.get("position", 0), entry.get("duration", 0)

    def set(self, url, position, duration):
        self.data[url] = {"position": round(position), "duration": round(duration), "at": round(time.time())}
        if len(self.data) > 500:                               # keep the newest
            keep = sorted(self.data.items(), key=lambda kv: -kv[1].get("at", 0))[:400]
            self.data = dict(keep)

    def save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data))
            tmp.replace(self.path)
        except OSError:
            pass


def podcasts_view(settings, found, progress, player):
    if not feed_urls(settings.get("feeds")):
        return {"available": False, "reason": "noFeeds"}
    if not player.get("present"):
        return {"available": False, "reason": "noPlayer"}
    if found is None:
        return {"available": False, "reason": "loading"}
    if not found["shows"]:
        return {"available": False, "reason": "offline"}
    episodes = []
    for show in found["shows"]:
        for episode in show["episodes"]:
            position, duration = progress.get(episode["url"])
            now = player.get("kind") == "podcast" and player.get("url") == episode["url"]
            if now:
                position, duration = player.get("position", 0), player.get("duration") or duration
            duration = duration or episode["duration"]
            episodes.append({"show": show["title"], "title": episode["title"], "url": episode["url"],
                             "date": episode["date"], "position": position, "duration": duration,
                             "progress": round(min(1.0, position / duration), 3) if duration else 0,
                             "done": bool(duration) and position >= duration - 30,
                             "playing": now and player.get("playing", False), "current": now})
    episodes.sort(key=lambda e: -e["date"])
    return {"available": True, "episodes": episodes[:int(settings.get("count") or 8)],
            "error": found["errors"] > 0, "buffering": player.get("buffering")}


class Player:
    """One stream at a time for radio and podcasts, with Qt Multimedia; made when first needed."""

    def __init__(self, parent=None, progress=None):
        self.parent = parent
        self.progress = progress or Progress()
        self.media = None
        self.kind = self.url = ""
        self.error = ""
        self.volume = 80
        self._saved_at = 0
        try:
            from PySide6 import QtMultimedia  # noqa: F401
            self.present = True
        except ImportError:
            self.present = False

    def _make(self):
        if self.media is None:
            from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
            self.output = QAudioOutput(self.parent)
            self.output.setVolume(self.volume / 100)
            self.media = QMediaPlayer(self.parent)
            self.media.setAudioOutput(self.output)
            self.media.errorOccurred.connect(lambda _e, text: setattr(self, "error", text or "error"))
        return self.media

    def play(self, kind, url):
        from PySide6.QtCore import QUrl
        if not self.present or not stream_url(url):
            return False
        media = self._make()
        if self.url == url and self.kind == kind:
            if self.playing:
                self.pause()
            else:
                media.play()
            return True
        self.remember()
        self.kind, self.url, self.error = kind, url, ""
        media.setSource(QUrl(url))
        if kind == "podcast":
            position, duration = self.progress.get(url)
            if position and not (duration and position >= duration - 30):
                media.setPosition(int(position * 1000))
        media.play()
        return True

    def pause(self):
        if self.media:
            if self.kind == "radio":
                self.media.stop()
            else:
                self.media.pause()
            self.remember()

    def stop(self):
        if self.media:
            self.remember()
            self.media.stop()
            from PySide6.QtCore import QUrl
            self.media.setSource(QUrl())
        self.kind = self.url = ""

    def seek(self, seconds):
        if self.media and self.kind == "podcast":
            self.media.setPosition(max(0, self.media.position() + int(seconds * 1000)))

    def set_volume(self, percent):
        self.volume = max(0, min(100, int(percent)))
        if self.media:
            self.output.setVolume(self.volume / 100)

    @property
    def playing(self):
        if not self.media:
            return False
        from PySide6.QtMultimedia import QMediaPlayer
        return self.media.playbackState() == QMediaPlayer.PlaybackState.PlayingState

    def remember(self, every=0):
        """Saves the podcast position, at most every `every` seconds."""
        if not (self.media and self.kind == "podcast" and self.url):
            return
        if time.monotonic() - self._saved_at < every:
            return
        self._saved_at = time.monotonic()
        self.progress.set(self.url, self.media.position() / 1000, self.media.duration() / 1000)
        self.progress.save()

    def state(self):
        if not self.media:
            return {"present": self.present, "kind": "", "url": "", "volume": self.volume}
        from PySide6.QtMultimedia import QMediaPlayer
        status = self.media.mediaStatus()
        return {"present": self.present, "kind": self.kind, "url": self.url, "playing": self.playing,
                "position": self.media.position() / 1000, "duration": self.media.duration() / 1000,
                "buffering": self.playing and status in (QMediaPlayer.MediaStatus.LoadingMedia,
                                                         QMediaPlayer.MediaStatus.StalledMedia,
                                                         QMediaPlayer.MediaStatus.BufferingMedia),
                "error": self.error, "volume": self.volume}
