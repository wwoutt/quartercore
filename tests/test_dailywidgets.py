# Tests for dailywidgets.py: the quote or word of the day and the web page address
# Author: wwoutt (2026-12-24), written by Claude (Anthropic)
# License: GPL-3.0 or later

import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quartercore import dailywidgets as w  # noqa: E402


class DailyTest(unittest.TestCase):
    def test_same_all_day(self):
        day = date(2026, 12, 24)
        self.assertEqual(w.daily_view({"kind": "quote"}, "en", day), w.daily_view({"kind": "quote"}, "en", day))
        texts = {w.daily_view({"kind": "quote"}, "en", date(2026, 1, d))["text"] for d in range(1, 29)}
        self.assertGreater(len(texts), 10)                       # it changes from day to day
        both = [w.daily_view({}, "en", date(2026, 3, d))["kind"] for d in (1, 2)]
        self.assertEqual(sorted(both), ["quote", "word"])

    def test_words_by_language(self):
        dutch = w.daily_view({"kind": "word"}, "nl", date(2026, 12, 24))["word"]
        self.assertIn(dutch, [x[0] for x in w.WORDS["nl"]])
        other = w.daily_view({"kind": "word"}, "fr", date(2026, 12, 24))["word"]
        self.assertIn(other, [x[0] for x in w.WORDS["en"]])        # English when there are no words

    def test_own_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "mine.txt")
            path.write_text("# a comment\nStay curious — Me\n\nkoffie: het beste begin van de dag\n")
            lines = w.own_lines(str(path))
            self.assertEqual(len(lines), 2)
            self.assertEqual(w.split_quote(lines[0]), ("Stay curious", "Me"))
            self.assertEqual(w.split_word(lines[1]), ("koffie", "het beste begin van de dag"))
            view = w.daily_view({"ownFile": str(path), "kind": "quote"}, "en", date(2026, 1, 1), own=lines)
            self.assertTrue(view["available"])
            self.assertEqual(w.daily_view({"ownFile": str(path)}, "en", own=[])["reason"], "emptyFile")
        self.assertIsNone(w.own_lines("/nonexistent/quotes.txt"))
        self.assertEqual(w.daily_view({"ownFile": "/x"}, "en", own=None)["reason"], "noFile")


class WebPageTest(unittest.TestCase):
    def test_address(self):
        self.assertEqual(w.page_url("homeassistant.local:8123/lovelace/0"), "http://homeassistant.local:8123/lovelace/0")
        self.assertEqual(w.page_url("https://grafana.example/d/x"), "https://grafana.example/d/x")
        for bad in ("javascript:alert(1)", "file:///etc/passwd", "data:text/html,x", "ftp://x", ""):
            self.assertEqual(w.page_url(bad), "", bad)
        view = w.page_view({"url": "https://Grafana.example/d", "zoom": 500}, True)
        self.assertEqual((view["host"], view["zoom"]), ("grafana.example", 3.0))
        self.assertEqual(w.page_view({"url": "x.org"}, False)["reason"], "noWebEngine")
        self.assertEqual(w.page_view({}, True)["reason"], "notSet")


if __name__ == "__main__":
    unittest.main()
