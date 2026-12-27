# What the XENEON EDGE widgets 109-113 show: air and pollen, sun and moon, travel time,
# departures and a photo slideshow
# Author: wwoutt (2026-12-24), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Air quality and pollen come from Open-Meteo (pollen only in Europe), the sun and moon are
# calculated here (no internet), travel times from Home Assistant travel-time sensors (with
# traffic) or the public OSRM router (without traffic), departures from Transitous (open
# timetables of De Lijn, NMBS/SNCB, NS and many more, worldwide) and photos from a folder on
# this computer. None of these need an account or a key.

import json
import math
import os
import random
import re
import time
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import homelabwidgets as homelab

# --- air quality and pollen (109) ---

AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
POLLEN = ("alder", "birch", "grass", "mugwort", "olive", "ragweed")
AIR_LEVELS = ((20, "good"), (40, "fair"), (60, "moderate"), (80, "poor"), (100, "veryPoor"))


def fetch_air(latitude, longitude, base=AIR_URL, get=homelab._get):
    fields = ["european_aqi", "us_aqi", "pm2_5", "pm10", "ozone", "nitrogen_dioxide"] + [p + "_pollen" for p in POLLEN]
    url = base + "?" + urllib.parse.urlencode({"latitude": latitude, "longitude": longitude,
                                               "current": ",".join(fields), "timezone": "auto"})
    return json.loads(get(url, timeout=10)[0]).get("current") or {}


def air_level(aqi):
    if aqi is None:
        return ""
    for top, name in AIR_LEVELS:
        if aqi <= top:
            return name
    return "extremelyPoor"


def pollen_level(grains):
    return "none" if grains < 1 else "low" if grains < 10 else "moderate" if grains < 50 else "high"


def air_view(found):
    if found is None:
        return {"available": False, "reason": "loading"}
    if found.get("error") and not found.get("current"):
        return {"available": False, "reason": "offline"}
    now = found.get("current") or {}
    aqi = now.get("european_aqi")
    pollen = [{"name": p, "grains": round(now[p + "_pollen"]), "level": pollen_level(now[p + "_pollen"])}
              for p in POLLEN if isinstance(now.get(p + "_pollen"), (int, float))]
    pollen.sort(key=lambda p: -p["grains"])
    return {"available": True, "aqi": aqi, "level": air_level(aqi), "usAqi": now.get("us_aqi"),
            "pm25": now.get("pm2_5"), "pm10": now.get("pm10"), "ozone": now.get("ozone"),
            "no2": now.get("nitrogen_dioxide"), "pollen": pollen[:4], "hasPollen": bool(pollen),
            "stale": bool(found.get("error"))}


# --- sun and moon (110), calculated here ---

def _unix(jd):
    return (jd - 2440587.5) * 86400


def sun_times(latitude, longitude, day):
    """Sunrise, solar noon and sunset (unix times) on a date; rise/set None in polar day or night."""
    jd_noon = datetime(day.year, day.month, day.day, 12, tzinfo=timezone.utc).timestamp() / 86400 + 2440587.5
    n = round(jd_noon - 2451545.0 + 0.0008)
    j = n - longitude / 360
    m = (357.5291 + 0.98560028 * j) % 360
    mr = math.radians(m)
    c = 1.9148 * math.sin(mr) + 0.02 * math.sin(2 * mr) + 0.0003 * math.sin(3 * mr)
    lam = math.radians((m + c + 180 + 102.9372) % 360)
    transit = 2451545.0 + j + 0.0053 * math.sin(mr) - 0.0069 * math.sin(2 * lam)
    decl = math.asin(math.sin(lam) * math.sin(math.radians(23.4397)))
    phi = math.radians(latitude)
    cos_w = (math.sin(math.radians(-0.833)) - math.sin(phi) * math.sin(decl)) / (math.cos(phi) * math.cos(decl))
    noon = _unix(transit)
    if cos_w > 1:
        return {"rise": None, "set": None, "noon": noon, "polar": "night"}
    if cos_w < -1:
        return {"rise": None, "set": None, "noon": noon, "polar": "day"}
    w = math.degrees(math.acos(cos_w)) / 360
    return {"rise": _unix(transit - w), "set": _unix(transit + w), "noon": noon, "polar": ""}


SYNODIC = 29.530588853
NEW_MOON = 947182440            # 2000-01-06 18:14 UTC
PHASES = ("new", "waxingCrescent", "firstQuarter", "waxingGibbous", "full", "waningGibbous", "lastQuarter",
          "waningCrescent")


def moon(now):
    age = ((now - NEW_MOON) / 86400) % SYNODIC
    lit = (1 - math.cos(2 * math.pi * age / SYNODIC)) / 2
    phase = PHASES[int((age / SYNODIC * 8) + 0.5) % 8]
    to_full = (SYNODIC / 2 - age) % SYNODIC
    to_new = (SYNODIC - age) % SYNODIC
    return {"age": round(age, 1), "lit": round(lit, 3), "phase": phase, "waxing": age < SYNODIC / 2,
            "nextFull": now + to_full * 86400, "nextNew": now + to_new * 86400}


def sun_view(latitude, longitude, now=None, offset=None):
    """offset: seconds east of UTC of the place's day (the computer's own when None)."""
    if latitude is None or longitude is None:
        return {"available": False, "reason": "notSet"}
    now = time.time() if now is None else now
    if offset is None:
        offset = datetime.fromtimestamp(now).astimezone().utcoffset().total_seconds()
    day = datetime.fromtimestamp(now + offset, timezone.utc).date()
    today = sun_times(latitude, longitude, day)
    yesterday = sun_times(latitude, longitude, day - timedelta(days=1))

    def length(t):
        if t["polar"]:
            return 86400 if t["polar"] == "day" else 0
        return t["set"] - t["rise"]
    up = today["polar"] == "day" or (not today["polar"] and today["rise"] <= now < today["set"])
    progress = (now - today["rise"]) / length(today) if not today["polar"] and up else (1 if today["polar"] == "day" else 0)
    def clock(t):
        return datetime.fromtimestamp(t + offset, timezone.utc).strftime("%H:%M") if t else ""
    return {"available": True, "rise": today["rise"], "set": today["set"], "noon": today["noon"],
            "riseText": clock(today["rise"]), "setText": clock(today["set"]),
            "polar": today["polar"], "dayLength": length(today), "change": length(today) - length(yesterday),
            "up": up, "progress": round(max(0, min(1, progress)), 3), "moon": moon(now)}


# --- travel time (111) ---

GEOCODE_URL = "https://api.transitous.org/api/v1/geocode"
OSRM_URL = "https://router.project-osrm.org/route/v1/driving/%s,%s;%s,%s?overview=false"
COORDINATES = re.compile(r"\s*(-?\d{1,2}(?:\.\d+)?)\s*,\s*(-?\d{1,3}(?:\.\d+)?)\s*")


def parse_routes(text, count=4):
    """Lines "Name=from > to": addresses, places or "lat,lon"."""
    out = []
    for part in re.split(r"[|\n]+", text or ""):
        name, _, rest = part.partition("=")
        start, sep, end = rest.partition(">")
        if sep and start.strip() and end.strip():
            out.append({"name": name.strip()[:40] or start.strip()[:40], "from": start.strip()[:200],
                        "to": end.strip()[:200]})
    return out[:count]


def geocode(text, kind=None, get=homelab._get):
    """(lat, lon, name) for "lat,lon" or a place; Transitous' geocoder, the first hit."""
    found = COORDINATES.fullmatch(text or "")
    if found:
        return float(found.group(1)), float(found.group(2)), text.strip()
    query = {"text": text}
    if kind:
        query["type"] = kind
    hits = json.loads(get(GEOCODE_URL + "?" + urllib.parse.urlencode(query), timeout=10)[0])
    if not hits:
        return None
    return hits[0]["lat"], hits[0]["lon"], hits[0].get("name") or text


def fetch_route(start, end, get=homelab._get):
    data = json.loads(get(OSRM_URL % (start[1], start[0], end[1], end[0]), timeout=12)[0])
    if data.get("code") != "Ok" or not data.get("routes"):
        return None
    route = data["routes"][0]
    return {"minutes": round(route["duration"] / 60), "km": round(route["distance"] / 1000, 1)}


def ha_travel(entity, state):
    """A travel-time sensor of Home Assistant (Waze, Google Maps, HERE …): minutes, with traffic."""
    try:
        minutes = float(state["state"])
    except (TypeError, ValueError, KeyError):
        return None
    attributes = state.get("attributes") or {}
    unit = str(attributes.get("unit_of_measurement") or "min").lower()
    minutes *= 60 if unit in ("h", "hours") else 1 / 60 if unit in ("s", "sec") else 1
    km = attributes.get("distance")
    return {"name": attributes.get("friendly_name") or entity, "minutes": round(minutes),
            "km": round(float(km), 1) if isinstance(km, (int, float)) else None, "traffic": True,
            "route": str(attributes.get("route") or "")[:80]}


def travel_view(settings, routes_found, ha_states):
    rows = []
    for entity, state in ha_states:
        found = ha_travel(entity, state)
        if found:
            rows.append(found)
    for route in parse_routes(settings.get("routes")):
        found = (routes_found or {}).get(route["from"] + ">" + route["to"])
        rows.append(dict({"name": route["name"], "traffic": False, "route": ""},
                         **(found if found and "minutes" in found else {"minutes": None, "km": None,
                                                                         "missing": bool(found)})))
    if not rows:
        return {"available": False, "reason": "notSet"}
    usual = settings.get("usualMinutes")
    for row in rows:
        row["late"] = bool(usual and row["minutes"] is not None and row["minutes"] > int(usual) * 1.2)
    return {"available": True, "routes": rows}


# --- departures (112) ---

STOPTIMES_URL = "https://api.transitous.org/api/v1/stoptimes"
TRAINS = {"RAIL", "REGIONAL_RAIL", "REGIONAL_FAST_RAIL", "HIGHSPEED_RAIL", "LONG_DISTANCE", "NIGHT_RAIL", "SUBURBAN",
          "METRO"}
LOCAL = {"BUS", "TRAM", "COACH", "SUBWAY", "FERRY", "CABLE_CAR", "FUNICULAR", "AREAL_LIFT", "TROLLEYBUS"}


def _stamp(text):
    try:
        return datetime.fromisoformat(str(text).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def find_stop(text, get=homelab._get):
    """(stop id, name) for a stop name, or the id itself (it has a colon); None when not found."""
    if ":" in text and " " not in text.strip():
        return text.strip(), text.strip()
    hits = json.loads(get(GEOCODE_URL + "?" + urllib.parse.urlencode({"text": text, "type": "STOP"}), timeout=10)[0])
    hits = [h for h in hits if h.get("id")]
    return (hits[0]["id"], hits[0].get("name") or text) if hits else None


def fetch_departures(stop_id, count, get=homelab._get):
    url = STOPTIMES_URL + "?" + urllib.parse.urlencode({"stopId": stop_id, "n": max(10, count * 3)})
    data = json.loads(get(url, timeout=12)[0])
    out = []
    for s in data.get("stopTimes") or []:
        place = s.get("place") or {}
        when, planned = _stamp(place.get("departure")), _stamp(place.get("scheduledDeparture"))
        if when is None:
            continue
        out.append({"line": str(s.get("routeShortName") or s.get("displayName") or "")[:12],
                    "to": str(s.get("headsign") or "")[:60], "mode": s.get("mode") or "",
                    "time": when, "delay": round((when - planned) / 60) if planned else 0,
                    "realTime": bool(s.get("realTime")), "cancelled": bool(s.get("cancelled") or s.get("tripCancelled")),
                    "track": str(place.get("track") or "")[:6],
                    "color": "#" + s["routeColor"] if re.fullmatch(r"[0-9a-fA-F]{6}", str(s.get("routeColor") or "")) else "",
                    "textColor": "#" + s["routeTextColor"] if re.fullmatch(r"[0-9a-fA-F]{6}", str(s.get("routeTextColor") or "")) else ""})
    return out


def departures_view(settings, found, now=None):
    if not (settings.get("stop") or "").strip():
        return {"available": False, "reason": "notSet"}
    if found is None:
        return {"available": False, "reason": "loading"}
    if found.get("noStop"):
        return {"available": False, "reason": "noStop"}
    if found.get("error") and not found.get("departures"):
        return {"available": False, "reason": "offline"}
    now = time.time() if now is None else now
    only = settings.get("only") or "all"
    lines = {n.lower() for n in re.split(r"[\s,]+", settings.get("lines") or "") if n}
    towards = (settings.get("towards") or "").strip().lower()
    rows = [d for d in found.get("departures") or [] if d["time"] > now - 30
            and (only == "all" or (only == "train") == (d["mode"] in TRAINS))
            and (not lines or d["line"].lower() in lines) and (not towards or towards in d["to"].lower())]
    rows.sort(key=lambda d: d["time"])
    count = max(1, min(12, int(settings.get("count") or 6)))
    return {"available": True, "stop": found.get("stopName") or "", "departures": rows[:count],
            "stale": bool(found.get("error"))}


# --- photo slideshow (113) ---

PHOTO_TYPES = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}


def photo_folder(text):
    text = (text or "").strip()
    if not text:
        try:
            from PySide6.QtCore import QStandardPaths
            text = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.PicturesLocation)
        except Exception:
            text = "~/Pictures"
    return Path(os.path.expanduser(text))


def scan_photos(folder, depth=3, limit=5000):
    """Photos in a folder and its subfolders (hidden ones skipped), newest first."""
    found = []

    def walk(path, level):
        try:
            entries = list(os.scandir(path))
        except OSError:
            return
        for entry in entries:
            if len(found) >= limit or entry.name.startswith("."):
                continue
            try:
                if entry.is_dir(follow_symlinks=False):
                    if level < depth:
                        walk(entry.path, level + 1)
                elif entry.is_file() and os.path.splitext(entry.name)[1].lower() in PHOTO_TYPES:
                    found.append((entry.stat().st_mtime, entry.path))
            except OSError:
                continue
    if not folder.is_dir():
        return None
    walk(str(folder), 0)
    found.sort(reverse=True)
    return [p for _, p in found]


def photos_view(settings, photos, index):
    if photos is None:
        return {"available": False, "reason": "noFolder", "folder": str(photo_folder(settings.get("folder")))}
    if not photos:
        return {"available": False, "reason": "noPhotos", "folder": str(photo_folder(settings.get("folder")))}
    path = photos[index % len(photos)]
    return {"available": True, "photo": Path(path).as_uri(), "name": Path(path).stem[:80],
            "count": len(photos), "number": index % len(photos) + 1}


def next_photo(index, count, shuffle, rng=random):
    if count <= 1:
        return 0
    if shuffle:
        step = rng.randrange(1, count)
        return (index + step) % count
    return (index + 1) % count
