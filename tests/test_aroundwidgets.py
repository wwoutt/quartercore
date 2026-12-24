# Tests for aroundwidgets.py: air, sun and moon, travel, departures and photos (fake downloads only)
# Author: wwoutt (2026-12-24), written by Claude (Anthropic)
# License: GPL-3.0 or later

import json
import os
import sys
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quartercore import aroundwidgets as w  # noqa: E402


def utc(*args):
    return datetime(*args, tzinfo=timezone.utc).timestamp()


class AirTest(unittest.TestCase):
    def test_air(self):
        def get(url, **k):
            self.assertIn("european_aqi", url)
            return json.dumps({"current": {"european_aqi": 47, "pm2_5": 12.3, "birch_pollen": 0, "grass_pollen": 60.2,
                                           "alder_pollen": 4}}).encode(), "application/json"
        view = w.air_view({"current": w.fetch_air(51, 3.7, get=get)})
        self.assertEqual((view["aqi"], view["level"]), (47, "moderate"))
        self.assertEqual([(p["name"], p["level"]) for p in view["pollen"]],
                         [("grass", "high"), ("alder", "low"), ("birch", "none")])
        self.assertFalse(w.air_view({"current": {"european_aqi": 10}})["hasPollen"])     # outside Europe
        self.assertEqual(w.air_view({"error": True})["reason"], "offline")


class SunMoonTest(unittest.TestCase):
    def test_sun(self):
        brussels = w.sun_times(50.85, 4.35, date(2026, 6, 21))
        self.assertLess(abs(brussels["rise"] - utc(2026, 6, 21, 3, 29)), 180)     # 05:29 summer time
        self.assertLess(abs(brussels["set"] - utc(2026, 6, 21, 20, 0)), 180)      # 22:00 summer time
        self.assertEqual(w.sun_times(78.2, 15.6, date(2026, 12, 24))["polar"], "night")
        self.assertEqual(w.sun_times(78.2, 15.6, date(2026, 6, 21))["polar"], "day")
        view = w.sun_view(50.85, 4.35, now=utc(2026, 6, 21, 12), offset=7200)
        self.assertTrue(view["up"])
        self.assertEqual((view["riseText"], view["setText"]), ("05:28", "21:59"))      # within a minute of the almanac
        self.assertGreater(view["dayLength"], 16 * 3600)
        self.assertEqual(w.sun_view(None, None)["reason"], "notSet")

    def test_moon(self):
        full = w.moon(utc(2026, 12, 24, 1, 28))                   # a full moon
        self.assertEqual(full["phase"], "full")
        self.assertGreater(full["lit"], 0.99)
        self.assertEqual(w.moon(utc(2026, 12, 9, 0))["phase"], "new")


class TravelTest(unittest.TestCase):
    def test_routes(self):
        routes = w.parse_routes("Work=Gent > 51.22,4.40 | broken | =A > B")
        self.assertEqual([(r["name"], r["from"], r["to"]) for r in routes],
                         [("Work", "Gent", "51.22,4.40"), ("A", "A", "B")])
        self.assertEqual(w.geocode("51.2, 4.4"), (51.2, 4.4, "51.2, 4.4"))       # nothing fetched

        def get(url, **k):
            if "geocode" in url:
                return json.dumps([{"lat": 51.05, "lon": 3.72, "name": "Gent"}]).encode(), "application/json"
            self.assertIn("/3.72,51.05;4.4,51.22", url)
            return json.dumps({"code": "Ok", "routes": [{"duration": 3000, "distance": 60377}]}).encode(), ""
        start = w.geocode("Gent", get=get)
        self.assertEqual(w.fetch_route(start, (51.22, 4.4), get), {"minutes": 50, "km": 60.4})

    def test_view(self):
        waze = {"state": "35", "attributes": {"friendly_name": "To work", "distance": 41.2, "route": "E40"}}
        view = w.travel_view({"routes": "Home=A > B", "usualMinutes": 25}, {"A>B": {"minutes": 20, "km": 9.0}},
                             [("sensor.waze", waze)])
        self.assertEqual([(r["name"], r["minutes"], r["traffic"], r["late"]) for r in view["routes"]],
                         [("To work", 35, True, True), ("Home", 20, False, False)])
        self.assertTrue(w.travel_view({"routes": "X=A > B"}, {"A>B": {"missing": True}}, [])["routes"][0]["missing"])
        self.assertEqual(w.travel_view({}, None, [])["reason"], "notSet")


class DeparturesTest(unittest.TestCase):
    def test_departures(self):
        data = {"stopTimes": [
            {"mode": "TRAM", "routeShortName": "T4", "routeColor": "e40521", "headsign": "Moscou", "realTime": True,
             "place": {"departure": "2026-12-24T09:05:00Z", "scheduledDeparture": "2026-12-24T09:02:00Z"}},
            {"mode": "REGIONAL_RAIL", "displayName": "IC 3031", "routeColor": "bad;", "headsign": "Antwerpen",
             "place": {"departure": "2026-12-24T09:09:00Z", "scheduledDeparture": "2026-12-24T09:09:00Z",
                       "track": "4"}, "cancelled": True}]}

        def get(url, **k):
            if "geocode" in url:
                return json.dumps([{"id": "be:1", "name": "Gent-Sint-Pieters"}]).encode(), ""
            return json.dumps(data).encode(), ""
        self.assertEqual(w.find_stop("Gent", get), ("be:1", "Gent-Sint-Pieters"))
        self.assertEqual(w.find_stop("be-delijn:123"), ("be-delijn:123", "be-delijn:123"))
        rows = w.fetch_departures("be:1", 6, get)
        self.assertEqual([(r["line"], r["delay"], r["color"], r["cancelled"]) for r in rows],
                         [("T4", 3, "#e40521", False), ("IC 3031", 0, "", True)])
        found = {"stopName": "Gent", "departures": rows}
        now = utc(2026, 12, 24, 9)
        self.assertEqual(len(w.departures_view({"stop": "Gent"}, found, now)["departures"]), 2)
        self.assertEqual([d["line"] for d in w.departures_view({"stop": "Gent", "only": "train"}, found, now)
                          ["departures"]], ["IC 3031"])
        self.assertEqual([d["line"] for d in w.departures_view({"stop": "Gent", "only": "local"}, found, now)
                          ["departures"]], ["T4"])
        self.assertEqual(w.departures_view({"stop": "x"}, {"noStop": True})["reason"], "noStop")
        self.assertEqual(w.departures_view({}, None)["reason"], "notSet")


class PhotosTest(unittest.TestCase):
    def test_scan(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "trip").mkdir()
            (root / ".hidden").mkdir()
            for name in ("a.jpg", "trip/b.PNG", ".hidden/c.jpg", "notes.txt"):
                (root / name).write_bytes(b"x")
            os.utime(root / "a.jpg", (1, 1))
            photos = w.scan_photos(root)
            self.assertEqual([Path(p).name for p in photos], ["b.PNG", "a.jpg"])
            view = w.photos_view({"folder": tmp}, photos, 3)
            self.assertEqual((view["number"], view["count"], view["photo"][:7]), (2, 2, "file://"))
        self.assertIsNone(w.scan_photos(Path("/nonexistent/folder")))
        self.assertEqual(w.photos_view({"folder": "/x"}, None, 0)["reason"], "noFolder")
        self.assertEqual(w.photos_view({"folder": "/x"}, [], 0)["reason"], "noPhotos")
        self.assertEqual(w.next_photo(4, 5, False), 0)
        self.assertNotEqual(w.next_photo(2, 5, True), 2)


if __name__ == "__main__":
    unittest.main()
