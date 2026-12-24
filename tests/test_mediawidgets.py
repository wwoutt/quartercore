# Tests for mediawidgets.py: spectrum maths, lyrics, Spotify links, radio and podcasts with fakes
# Author: wwoutt (2026-12-24), written by Claude (Anthropic)
# License: GPL-3.0 or later

import io
import json
import math
import sys
import tempfile
import urllib.error
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quartercore import mediawidgets as m  # noqa: E402

FEED = b"""<?xml version="1.0"?>
<rss xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" version="2.0"><channel>
<title>Show</title><itunes:image href="https://example.org/cover.jpg"/>
<item><title>Old</title><pubDate>Mon, 01 Dec 2025 10:00:00 +0000</pubDate>
  <enclosure url="https://example.org/1.mp3" type="audio/mpeg"/><itunes:duration>59:30</itunes:duration></item>
<item><title>New</title><pubDate>Tue, 02 Dec 2025 10:00:00 +0000</pubDate>
  <enclosure url="https://example.org/2.mp3" type="audio/mpeg"/><itunes:duration>3600</itunes:duration></item>
<item><title>No audio</title></item>
</channel></rss>"""


class SpectrumTest(unittest.TestCase):
    def test_fft_matches_dft(self):
        values = [math.sin(i * 0.3) + (i % 3) for i in range(16)]
        dft = [sum(v * complex(math.cos(-2 * math.pi * k * n / 16), math.sin(-2 * math.pi * k * n / 16))
                   for n, v in enumerate(values)) for k in range(16)]
        for a, b in zip(m.fft(values), dft):
            self.assertAlmostEqual(abs(a - b), 0, places=9)

    def test_sine_lights_its_band(self):
        edges = m.band_edges(16)
        self.assertEqual(len(edges), 16)
        tone = 2000
        samples = [int(20000 * math.sin(2 * math.pi * tone * i / m.RATE)) for i in range(m.SIZE)]
        bars = m.spectrum(samples, 16)
        loudest = bars.index(max(bars))
        start, end = edges[loudest]
        self.assertTrue(start <= tone * m.SIZE / m.RATE < end + 1)
        self.assertGreater(max(bars), 0.8)
        self.assertEqual(m.spectrum([0] * m.SIZE, 8), [0.0] * 8)
        self.assertEqual(m.spectrum([1, 2], 4), [0.0] * 4)

    def test_capture_with_fake_process(self):
        self.assertIsNone(m.capture_command(lambda name: None))
        self.assertEqual(m.capture_command(lambda name: name == "pw-record")[0], "pw-record")

        class Process:
            def __init__(self, *args, **kwargs):
                tone = [int(20000 * math.sin(2 * math.pi * 1000 * i / m.RATE)) for i in range(m.SIZE)]
                self.stdout = io.BytesIO(b"".join(v.to_bytes(2, "little", signed=True) for v in tone))
                self.terminated = False

            def terminate(self):
                self.terminated = True
        capture = m.Capture(which=lambda name: name == "parec", popen=Process)
        capture.start()
        deadline = time.monotonic() + 2
        while len(capture.samples) < m.SIZE and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertGreater(max(capture.bars(16)), 0.8)
        capture.stop()
        self.assertEqual(capture.bars(4), [0.0] * 4)


class LyricsTest(unittest.TestCase):
    PLAYING = {"title": "Song", "artists": ["Band"], "album": "LP", "length": 200.4, "position": 12, "playing": True}

    def test_parse_lrc(self):
        lines = m.parse_lrc("[00:12.50]Second\n[00:01.00][01:00.00]Again\nno stamp\n[ar:Band]")
        self.assertEqual(lines, [{"time": 1.0, "text": "Again"}, {"time": 12.5, "text": "Second"},
                                 {"time": 60.0, "text": "Again"}])

    def test_fetch_exact_then_search(self):
        asked = []

        def get(url, timeout=10, limit=0):
            asked.append(url)
            if "/api/get?" in url:
                raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
            return json.dumps([{"plainLyrics": "plain"}, {"syncedLyrics": "[00:01.00]Hi"}]).encode()
        key = m.track_key(self.PLAYING)
        self.assertEqual(key, ("Band", "Song", "LP", 200))
        found = m.fetch_lyrics(key, get)
        self.assertEqual(found["synced"], [{"time": 1.0, "text": "Hi"}])
        self.assertIn("duration=200", asked[0])
        self.assertEqual(m.fetch_lyrics(key, lambda *a, **k: b"[]"), {})

        def offline(*args, **kwargs):
            raise urllib.error.URLError("no network")
        with self.assertRaises(urllib.error.URLError):          # the kiosk shows "no internet?"
            m.fetch_lyrics(key, offline)
        self.assertEqual(m.fetch_lyrics(key, lambda *a, **k: json.dumps({"instrumental": True,
                                                                          "plainLyrics": ""}).encode()),
                         {"instrumental": True})

    def test_view(self):
        self.assertEqual(m.lyrics_view(None, None)["reason"], "nothing")
        self.assertEqual(m.lyrics_view(self.PLAYING, None)["reason"], "loading")
        self.assertEqual(m.lyrics_view(self.PLAYING, None, "offline")["reason"], "offline")
        self.assertEqual(m.lyrics_view(self.PLAYING, {})["reason"], "notFound")
        self.assertEqual(m.lyrics_view(self.PLAYING, {"instrumental": True})["reason"], "instrumental")
        view = m.lyrics_view(self.PLAYING, {"synced": [], "plain": "a\nb"})
        self.assertEqual((view["plain"], view["position"], view["artist"]), (["a", "b"], 12, "Band"))


class LinksTest(unittest.TestCase):
    def test_spotify(self):
        self.assertEqual(m.spotify_uri("https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M?si=x"),
                         "spotify:playlist:37i9dQZF1DXcBWIGoYBM5M")
        self.assertEqual(m.spotify_uri("https://open.spotify.com/intl-nl/album/4m2880jivSbbyEGAKfITCa"),
                         "spotify:album:4m2880jivSbbyEGAKfITCa")
        self.assertEqual(m.spotify_uri(" spotify:artist:4tZwfgrHOc3mvqYlEYSvVi "), "spotify:artist:4tZwfgrHOc3mvqYlEYSvVi")
        self.assertIsNone(m.spotify_uri("spotify:user:abc"))
        self.assertIsNone(m.spotify_uri("https://evil.example/playlist/37i9dQZF1DXcBWIGoYBM5M"))
        self.assertEqual(m.spotify_web("spotify:show:abcdefghij"), "https://open.spotify.com/show/abcdefghij")
        view = m.spotify_view({"playlists": "Hits=spotify:playlist:37i9dQZF1DXcBWIGoYBM5M | Bad=nope | no equals"},
                              False)
        self.assertEqual(view["buttons"], [{"name": "Hits", "ok": True}, {"name": "Bad", "ok": False}])
        self.assertFalse(view["running"])
        self.assertEqual(m.spotify_view({"playlists": ""}, True)["reason"], "noPlaylists")

    def test_radio(self):
        settings = {"stations": "One=https://a.example/stream | Two=ftp://x | =https://b.example/s"}
        view = m.radio_view(settings, {"present": True, "kind": "radio", "url": "https://a.example/stream"})
        self.assertEqual([(s["name"], s["ok"], s["playing"]) for s in view["stations"]],
                         [("One", True, True), ("Two", False, False), ("https://b.example/s", True, False)])
        self.assertEqual(m.radio_view(settings, {"present": False})["reason"], "noPlayer")
        self.assertEqual(m.radio_view({}, {"present": True})["reason"], "noStations")


class PodcastTest(unittest.TestCase):
    def test_parse_feed(self):
        show = m.parse_feed(FEED)
        self.assertEqual((show["title"], show["image"]), ("Show", "https://example.org/cover.jpg"))
        self.assertEqual([(e["title"], e["duration"]) for e in show["episodes"]], [("New", 3600), ("Old", 3570)])
        self.assertEqual(m.parse_duration("1:02:03"), 3723)
        self.assertEqual(m.parse_duration("bad"), 0)
        with self.assertRaises(ValueError):
            m.parse_feed(b"<html/>")

    def test_fetch_and_view(self):
        def get(url, timeout=10):
            if "broken" in url:
                raise OSError("down")
            return FEED
        self.assertEqual(m.feed_urls("https://a.example/feed  https://broken.example/x, not-a-link"),
                         ["https://a.example/feed", "https://broken.example/x"])
        found = m.fetch_feeds(["https://a.example/feed", "https://broken.example/x"], 10, get)
        self.assertEqual((len(found["shows"]), found["errors"]), (1, 1))
        with tempfile.TemporaryDirectory() as folder:
            progress = m.Progress(Path(folder) / "p.json")
            progress.set("https://example.org/1.mp3", 3560, 3570)
            progress.set("https://example.org/2.mp3", 900, 3600)
            progress.save()
            progress = m.Progress(Path(folder) / "p.json")
            self.assertEqual(progress.get("https://example.org/2.mp3"), (900, 3600))
            settings = {"feeds": "https://a.example/feed", "count": 5}
            player = {"present": True, "kind": "podcast", "url": "https://example.org/2.mp3", "playing": True,
                      "position": 1800, "duration": 3600}
            view = m.podcasts_view(settings, found, progress, player)
            new, old = view["episodes"]
            self.assertEqual((new["progress"], new["playing"], new["current"]), (0.5, True, True))
            self.assertTrue(old["done"])
            self.assertTrue(view["error"])
            self.assertEqual(m.podcasts_view({"feeds": ""}, found, progress, player)["reason"], "noFeeds")
            self.assertEqual(m.podcasts_view(settings, None, progress, player)["reason"], "loading")
            self.assertEqual(m.podcasts_view(settings, {"shows": [], "errors": 1}, progress, player)["reason"],
                             "offline")

    def test_progress_file_broken(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "p.json"
            path.write_text("[not a dict]")
            self.assertEqual(m.Progress(path).get("x"), (0, 0))


if __name__ == "__main__":
    unittest.main()
