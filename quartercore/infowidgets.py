# What the XENEON EDGE widgets 106-108 show from the internet: news, prices and rain
# Author: wwoutt (2026-12-24), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# News headlines from any RSS or Atom feed (106), crypto prices from CoinGecko and stock
# prices from Yahoo Finance, only to look at (107), and rain (108): the next two hours from
# Open-Meteo anywhere in the world, with the Buienradar map in the Netherlands and Belgium.
# None of these need an account or a key. Readers run in the background of the kiosk.

import html
import json
import re
import time
import urllib.parse
import xml.etree.ElementTree as ElementTree
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from . import homelabwidgets as homelab

# --- news (106) ---


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _text(element, name):
    for child in element:
        if _local(child.tag) == name:
            return "".join(child.itertext()).strip()
    return ""


def _clean(text):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text or ""))).strip()[:300]


def _when(text):
    text = (text or "").strip()
    if not text:
        return 0
    try:
        return parsedate_to_datetime(text).timestamp()
    except (TypeError, ValueError, IndexError):
        pass
    try:
        found = datetime.fromisoformat(text.replace("Z", "+00:00"))
        return (found if found.tzinfo else found.replace(tzinfo=timezone.utc)).timestamp()
    except ValueError:
        return 0


def _safe_link(text):
    text = (text or "").strip()
    return text if re.match(r"https?://", text) else ""


def parse_feed(data, count=8):
    """RSS 2.0, RSS 1.0 and Atom: the feed's title and its newest items."""
    if b"<!ENTITY" in data[:4096]:
        raise ValueError("entities in feed")          # never expand entities
    root = ElementTree.fromstring(data)
    title, items = "", []
    for element in root.iter():
        name = _local(element.tag)
        if name in ("channel", "feed") and not title:
            title = _clean(_text(element, "title"))
        elif name in ("item", "entry"):
            link = _text(element, "link")
            if not link:
                for child in element:
                    if _local(child.tag) == "link" and child.get("rel", "alternate") == "alternate":
                        link = child.get("href", "")
                        break
            when = _when(_text(element, "pubDate") or _text(element, "updated") or _text(element, "published")
                         or _text(element, "date"))
            headline = _clean(_text(element, "title"))
            if headline:
                items.append({"title": headline, "link": _safe_link(link), "time": when})
    if any(i["time"] for i in items):
        items.sort(key=lambda i: -i["time"])
    return {"title": title, "items": items[:count]}


def feed_url(text):
    """The first feed address (a widget can have several, see feed_urls)."""
    urls = feed_urls(text)
    return urls[0] if urls else ""


def feed_urls(text):
    """Up to 5 http(s) feed addresses, separated by spaces or new lines."""
    return [u for u in (text or "").split() if re.match(r"https?://\S+$", u)][:5]


def fetch_feed(url, count=8, get=homelab._get):
    return parse_feed(get(url, timeout=12, limit=2 << 20)[0], count)


def fetch_feeds(urls, count=8, get=None):
    """One feed as before; several mixed, newest first, each item with the name of its feed."""
    def fetch(url):
        return fetch_feed(url, count) if get is None else fetch_feed(url, count, get)
    if len(urls) == 1:
        return fetch(urls[0])
    items, failed = [], 0
    for url in urls:
        try:
            feed = fetch(url)
        except Exception:
            failed += 1
            continue
        items += [dict(i, source=feed["title"]) for i in feed["items"]]
    if failed == len(urls):
        raise OSError("no feed could be read")
    items.sort(key=lambda i: -(i["time"] or 0))
    return {"title": "", "items": items[:count]}


def news_view(settings, found):
    if not feed_url(settings.get("feedUrl")):
        return {"available": False, "reason": "notSet"}
    if found is None:
        return {"available": False, "reason": "loading"}
    if found.get("error") and not found.get("items"):
        return {"available": False, "reason": "offline"}
    return {"available": True, "title": found.get("title") or "", "items": found.get("items") or [],
            "stale": bool(found.get("error"))}


# --- prices (107) ---

COIN = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
SYMBOL = re.compile(r"[A-Za-z0-9.^=\-]{1,20}")


def coins(text):
    return [c for c in re.split(r"[\s,]+", (text or "").lower()) if COIN.fullmatch(c)][:8]


def symbols(text):
    return [c.upper() for c in re.split(r"[\s,]+", text or "") if SYMBOL.fullmatch(c)][:8]


def currency(text):
    text = (text or "eur").strip().lower()
    return text if re.fullmatch(r"[a-z]{3}", text) else "eur"


def fetch_crypto(ids, money, get=homelab._get):
    url = "https://api.coingecko.com/api/v3/simple/price?" + urllib.parse.urlencode(
        {"ids": ",".join(ids), "vs_currencies": money, "include_24hr_change": "true"})
    data = json.loads(get(url, timeout=10)[0])
    out = []
    for coin in ids:
        found = data.get(coin) or {}
        if isinstance(found.get(money), (int, float)):
            out.append({"name": coin.replace("-", " ").title(), "symbol": coin, "price": found[money],
                        "change": found.get(money + "_24h_change"), "currency": money.upper()})
    return out


def fetch_stock(symbol, get=homelab._get):
    url = "https://query1.finance.yahoo.com/v8/finance/chart/%s?range=1d&interval=1d" % urllib.parse.quote(symbol)
    meta = json.loads(get(url, timeout=10)[0])["chart"]["result"][0]["meta"]
    price = meta.get("regularMarketPrice")
    before = meta.get("chartPreviousClose") or meta.get("previousClose")
    if not isinstance(price, (int, float)):
        return None
    return {"name": meta.get("shortName") or symbol, "symbol": symbol, "price": price,
            "change": (price - before) / before * 100 if before else None,
            "currency": str(meta.get("currency") or "").upper()}


def fetch_prices(settings, get=homelab._get):
    out, failed = [], 0
    ids = coins(settings.get("crypto"))
    if ids:
        try:
            out += fetch_crypto(ids, currency(settings.get("currency")), get)
        except Exception:
            failed += 1
    for symbol in symbols(settings.get("stocks")):
        try:
            found = fetch_stock(symbol, get)
            if found:
                out.append(found)
        except Exception:
            failed += 1
    if not out and failed:
        raise OSError("prices not reachable")
    return {"prices": out, "at": time.time()}


def prices_view(settings, found):
    if not coins(settings.get("crypto")) and not symbols(settings.get("stocks")):
        return {"available": False, "reason": "notSet"}
    if found is None:
        return {"available": False, "reason": "loading"}
    if found.get("error") and not found.get("prices"):
        return {"available": False, "reason": "offline"}
    if not found.get("prices"):
        return {"available": False, "reason": "unknownNames"}
    return {"available": True, "prices": found["prices"], "at": found.get("at", 0), "stale": bool(found.get("error"))}


# --- rain (108) ---

RADAR = "https://image.buienradar.nl/2.0/image/single/RadarMapRain%s?height=512&width=500" \
        "&renderBackground=True&renderBranding=False&renderText=True"


def radar_region(settings, latitude, longitude):
    """NL or BE for the Buienradar map, "" for none; "auto" picks by the location."""
    chosen = str(settings.get("radar") or "auto").upper()
    if chosen in ("NL", "BE"):
        return chosen
    if chosen != "AUTO" or latitude is None or longitude is None:
        return ""
    if 50.75 <= latitude <= 53.7 and 3.2 <= longitude <= 7.3 and not (latitude < 51.35 and longitude < 5.9):
        return "NL"
    if 49.45 <= latitude <= 51.55 and 2.5 <= longitude <= 6.45:
        return "BE"
    return ""


def fetch_radar(region, get=homelab._get):
    data, kind = get(RADAR % region, timeout=15)
    if not kind.startswith("image/"):
        raise ValueError("not an image")
    return data


def fetch_rain(base, latitude, longitude, get=homelab._get):
    url = base + "?" + urllib.parse.urlencode({"latitude": latitude, "longitude": longitude,
                                               "minutely_15": "precipitation", "forecast_minutely_15": 9,
                                               "timezone": "auto"})
    data = json.loads(get(url, timeout=10)[0])
    block = data.get("minutely_15") or {}
    times, amounts = block.get("time") or [], block.get("precipitation") or []
    offset = data.get("utc_offset_seconds") or 0
    out = []
    for when, mm in zip(times, amounts):
        try:
            stamp = datetime.fromisoformat(when).replace(tzinfo=timezone.utc).timestamp() - offset
        except (TypeError, ValueError):
            continue
        out.append({"time": stamp, "mmPerHour": round(float(mm or 0) * 4, 1)})
    return out


def rain_view(found, region, image, now=None):
    if found is None:
        return {"available": False, "reason": "loading"}
    now = time.time() if now is None else now
    slots = [s for s in (found.get("slots") or []) if s["time"] + 900 > now][:8]
    if found.get("error") and not slots:
        return {"available": False, "reason": "offline"}
    wet = [s for s in slots if s["mmPerHour"] >= 0.1]
    raining = bool(slots) and slots[0]["mmPerHour"] >= 0.1
    if not wet:
        summary, at = "dry", 0
    elif raining:
        dry = next((s for s in slots if s["mmPerHour"] < 0.1), None)
        summary, at = ("rainUntil", dry["time"]) if dry else ("rainOn", 0)
    else:
        summary, at = "rainFrom", wet[0]["time"]
    return {"available": True, "slots": slots, "summary": summary, "at": at, "peak": max(
        [s["mmPerHour"] for s in slots] or [0]), "radar": region, "image": image or ""}
