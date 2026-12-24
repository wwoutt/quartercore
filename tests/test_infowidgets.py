# Tests for infowidgets.py: news feeds, prices and rain, with fake downloads (nothing is fetched)
# Author: wwoutt (2026-12-24), written by Claude (Anthropic)
# License: GPL-3.0 or later

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quartercore import infowidgets as w  # noqa: E402

RSS = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>World &amp; more</title>
<item><title>Older &lt;b&gt;story&lt;/b&gt;</title><link>https://example.org/1</link>
<pubDate>Wed, 23 Dec 2026 10:00:00 +0000</pubDate></item>
<item><title>Newest</title><link>javascript:alert(1)</link><pubDate>Thu, 24 Dec 2026 08:00:00 GMT</pubDate></item>
</channel></rss>"""
ATOM = b"""<feed xmlns="http://www.w3.org/2005/Atom"><title>Blog</title>
<entry><title>Post</title><link rel="alternate" href="https://example.org/post"/><updated>2026-12-24T07:00:00Z</updated></entry>
</feed>"""
BOMB = b"""<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;">]><rss><channel><title>&b;</title></channel></rss>"""


class NewsTest(unittest.TestCase):
    def test_rss_and_atom(self):
        feed = w.parse_feed(RSS)
        self.assertEqual(feed["title"], "World & more")
        self.assertEqual([(i["title"], i["link"]) for i in feed["items"]],
                         [("Newest", ""), ("Older story", "https://example.org/1")])   # only http(s) links
        atom = w.parse_feed(ATOM)
        self.assertEqual((atom["title"], atom["items"][0]["link"]), ("Blog", "https://example.org/post"))
        self.assertGreater(atom["items"][0]["time"], 0)
        with self.assertRaises(ValueError):
            w.parse_feed(BOMB)

    def test_view(self):
        self.assertEqual(w.news_view({"feedUrl": "ftp://x"}, None)["reason"], "notSet")
        self.assertEqual(w.news_view({"feedUrl": "https://x"}, None)["reason"], "loading")
        self.assertEqual(w.news_view({"feedUrl": "https://x"}, {"error": True})["reason"], "offline")
        stale = w.news_view({"feedUrl": "https://x"}, dict(w.parse_feed(RSS), error=True))
        self.assertTrue(stale["available"] and stale["stale"])
        urls = []
        w.fetch_feed("https://feed", get=lambda url, **k: (urls.append(url), (RSS, "text/xml"))[1])
        self.assertEqual(urls, ["https://feed"])


class PricesTest(unittest.TestCase):
    def test_fetch(self):
        def get(url, **k):
            if "coingecko" in url:
                self.assertIn("ids=bitcoin%2Cethereum", url)
                return json.dumps({"bitcoin": {"eur": 45000, "eur_24h_change": 1.5}}).encode(), "application/json"
            if "/AAPL" in url:
                return json.dumps({"chart": {"result": [{"meta": {"regularMarketPrice": 110, "chartPreviousClose": 100,
                                                                  "currency": "USD"}}]}}).encode(), "application/json"
            raise OSError("down")
        found = w.fetch_prices({"crypto": "bitcoin, ethereum, BAD!", "currency": "eur", "stocks": "aapl, nope"}, get)
        self.assertEqual([(p["symbol"], p["price"], round(p["change"], 1), p["currency"]) for p in found["prices"]],
                         [("bitcoin", 45000, 1.5, "EUR"), ("AAPL", 110, 10.0, "USD")])
        with self.assertRaises(OSError):
            w.fetch_prices({"stocks": "nope"}, get)
        self.assertEqual(w.currency("dollars"), "eur")

    def test_view(self):
        self.assertEqual(w.prices_view({}, None)["reason"], "notSet")
        self.assertEqual(w.prices_view({"crypto": "bitcoin"}, {"prices": []})["reason"], "unknownNames")
        self.assertEqual(w.prices_view({"crypto": "bitcoin"}, {"error": True})["reason"], "offline")


class RainTest(unittest.TestCase):
    def test_region(self):
        self.assertEqual(w.radar_region({}, 52.09, 5.12), "NL")         # Utrecht
        self.assertEqual(w.radar_region({}, 50.85, 4.35), "BE")         # Brussels
        self.assertEqual(w.radar_region({}, 40.71, -74.0), "")          # New York: no map
        self.assertEqual(w.radar_region({"radar": "none"}, 52.09, 5.12), "")
        self.assertEqual(w.radar_region({"radar": "BE"}, 40.71, -74.0), "BE")

    def test_forecast(self):
        def get(url, **k):
            self.assertIn("minutely_15=precipitation", url)
            return json.dumps({"utc_offset_seconds": 3600, "minutely_15": {
                "time": ["2026-12-24T10:00", "2026-12-24T10:15", "2026-12-24T10:30"],
                "precipitation": [0, 0.5, 0]}}).encode(), "application/json"
        slots = w.fetch_rain("https://weather", 52, 5, get)
        self.assertEqual([s["mmPerHour"] for s in slots], [0, 2.0, 0])
        self.assertEqual(slots[0]["time"], 1798102800.0)                    # 10:00 at +01:00 is 09:00 UTC
        view = w.rain_view({"slots": slots}, "NL", "radar/x?1", now=1798102800.0)
        self.assertEqual((view["summary"], view["at"], view["peak"]), ("rainFrom", 1798103700.0, 2.0))
        dry = w.rain_view({"slots": [dict(s, mmPerHour=0) for s in slots]}, "", "", now=1798102800.0)
        self.assertEqual(dry["summary"], "dry")
        self.assertEqual(w.rain_view({"error": True}, "", "")["reason"], "offline")

    def test_radar(self):
        self.assertEqual(w.fetch_radar("NL", lambda url, **k: (b"PNG", "image/png")), b"PNG")
        with self.assertRaises(ValueError):
            w.fetch_radar("NL", lambda url, **k: (b"<html>", "text/html"))


if __name__ == "__main__":
    unittest.main()
