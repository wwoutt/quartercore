# What the XENEON EDGE widgets 99-103 show from Home Assistant
# Author: wwoutt (2026-12-24), written by Claude (Anthropic)
# Modified by wwoutt, 2026-12-24: appliances (104) and parcels (105)
# License: GPL-3.0 or later
#
# Energy (99: solar, grid and home use), a thermostat with plus and minus (100), the lights per
# room (101), scenes as buttons (102) and who is home (103). Everything comes from the states
# Quartercore already reads (GET /api/states); the rooms come from one template that lists
# the areas and their lights (POST /api/template). Pictures of people go through Python and
# image://snapshot, so the token never reaches QML.

import json
import re
import time

ENTITY = re.compile(r"[a-z_]+\.[a-z0-9_]{1,200}")


def entities(text, prefix=None, count=24):
    found = [e for e in re.split(r"[\s,|]+", text or "") if ENTITY.fullmatch(e)]
    if prefix:
        found = [e for e in found if e.startswith(prefix)]
    return found[:count]


def _attributes(state):
    return (state or {}).get("attributes") or {}


def name_of(entity, state):
    return _attributes(state).get("friendly_name") or entity.split(".", 1)[-1].replace("_", " ")


def number(state):
    try:
        return float((state or {}).get("state"))
    except (TypeError, ValueError):
        return None


def watts(state):
    """A power sensor in W (kW and MW are converted)."""
    value = number(state)
    if value is None:
        return None
    unit = str(_attributes(state).get("unit_of_measurement") or "W")
    return value * {"kW": 1000, "MW": 1e6}.get(unit, 1)


def kwh(state):
    value = number(state)
    if value is None:
        return None
    unit = str(_attributes(state).get("unit_of_measurement") or "kWh")
    return value * {"Wh": 0.001, "MWh": 1000}.get(unit, 1)


# --- energy (99) ---

def energy_view(settings, state, configured):
    if not configured:
        return {"available": False, "reason": "noHomeAssistant"}
    if not (settings.get("solarPower") or settings.get("gridPower") or settings.get("homePower")):
        return {"available": False, "reason": "notSet"}

    def get(name, read=watts):
        entity = (settings.get(name) or "").strip()
        return read(state(entity)) if entity else None
    solar, grid, battery, home = get("solarPower"), get("gridPower"), get("batteryPower"), get("homePower")
    if grid is not None and settings.get("invertGrid"):
        grid = -grid
    if home is None and (solar is not None or grid is not None):
        home = (solar or 0) + (grid or 0) + (battery or 0)
    today = {"solar": get("solarToday", kwh), "imported": get("importToday", kwh),
             "exported": get("exportToday", kwh)}
    self_use = None
    if today["solar"] and today["exported"] is not None:
        self_use = round(max(0.0, min(1.0, (today["solar"] - today["exported"]) / today["solar"])), 3)
    return {"available": True, "solar": solar, "grid": grid, "battery": battery, "home": home,
            "importing": grid is not None and grid > 0, "exporting": grid is not None and grid < 0,
            "today": today, "selfUse": self_use}


# --- thermostat (100) ---

def thermostat_view(settings, state, configured):
    if not configured:
        return {"available": False, "reason": "noHomeAssistant"}
    entity = (settings.get("climateEntity") or "").strip()
    if not entity.startswith("climate."):
        return {"available": False, "reason": "notSet"}
    found = state(entity)
    if not found or found.get("state") in ("unavailable", "unknown"):
        return {"available": False, "reason": "unavailable"}
    a = _attributes(found)
    modes = [m for m in a.get("hvac_modes") or [] if m in ("off", "heat", "cool", "heat_cool", "auto", "dry", "fan_only")]
    return {"available": True, "entity": entity, "name": name_of(entity, found), "mode": found.get("state"),
            "current": a.get("current_temperature"), "target": a.get("temperature"),
            "low": a.get("target_temp_low"), "high": a.get("target_temp_high"),
            "humidity": a.get("current_humidity"), "action": a.get("hvac_action") or "",
            "step": a.get("target_temp_step") or (0.5 if a.get("temperature_unit", "°C") == "°C" else 1),
            "min": a.get("min_temp", 7), "max": a.get("max_temp", 35), "modes": modes[:5],
            "unit": a.get("temperature_unit") or "°C"}


def clamp_target(value, low, high, step):
    step = step or 0.5
    return round(max(low, min(high, round(value / step) * step)), 2)


# --- lights per room (101) ---

ROOMS_TEMPLATE = (
    "{% set ns = namespace(rooms=[]) %}"
    "{% for area in areas() %}"
    "{% set lights = area_entities(area) | select('match', 'light\\\\.') | list %}"
    "{% if lights %}{% set ns.rooms = ns.rooms + [{'name': area_name(area), 'lights': lights}] %}{% endif %}"
    "{% endfor %}{{ ns.rooms | tojson }}")


def parse_rooms(text):
    try:
        rows = json.loads(text or "[]")
    except ValueError:
        return None
    return [{"name": str(r.get("name") or "?"), "lights": [l for l in r.get("lights") or [] if ENTITY.fullmatch(l)]}
            for r in rows if isinstance(r, dict)] if isinstance(rows, list) else None


def rooms_view(settings, rooms, state, configured):
    if not configured:
        return {"available": False, "reason": "noHomeAssistant"}
    if rooms is None:
        return {"available": False, "reason": "loading"}
    wanted = [n.strip().lower() for n in (settings.get("rooms") or "").split(",") if n.strip()]
    out = []
    for room in rooms:
        if wanted and room["name"].lower() not in wanted:
            continue
        lights = [(e, state(e)) for e in room["lights"]]
        lights = [(e, s) for e, s in lights if s and s.get("state") not in ("unavailable", "unknown")]
        if not lights:
            continue
        on = [s for _, s in lights if s.get("state") == "on"]
        levels = [_attributes(s).get("brightness") for s in on if _attributes(s).get("brightness") is not None]
        out.append({"name": room["name"], "lights": [e for e, _ in lights], "on": len(on), "count": len(lights),
                    "brightness": round(sum(levels) / len(levels) / 255, 2) if levels else (1 if on else 0)})
    if wanted:
        out.sort(key=lambda r: wanted.index(r["name"].lower()))
    if not out:
        return {"available": False, "reason": "noRooms"}
    return {"available": True, "rooms": out[:16], "on": sum(r["on"] > 0 for r in out)}


# --- scenes (102) ---

def scenes_view(settings, states, configured, now=None):
    """states: all states as {entity: state}."""
    if not configured:
        return {"available": False, "reason": "noHomeAssistant"}
    now = time.time() if now is None else now
    chosen = entities(settings.get("scenes"))
    chosen = [e for e in chosen if e.split(".")[0] in ("scene", "script")]
    if not chosen:
        chosen = sorted(e for e in states if e.startswith("scene."))[:16]
    out = []
    for entity in chosen:
        found = states.get(entity)
        if not found:
            continue
        recent = False
        if entity.startswith("scene."):
            recent = _age(found.get("state"), now) < 300
        else:
            recent = found.get("state") == "on"
        out.append({"entity": entity, "name": name_of(entity, found), "recent": recent})
    if not out:
        return {"available": False, "reason": "noScenes"}
    return {"available": True, "scenes": out}


def _age(stamp, now):
    """Seconds since an ISO time (a scene's state is when it last ran)."""
    from datetime import datetime
    try:
        return now - datetime.fromisoformat(str(stamp).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 1e9


# --- presence (103) ---

ZONE_HOME = {"home"}


def presence_view(settings, states, configured, pictures):
    if not configured:
        return {"available": False, "reason": "noHomeAssistant"}
    chosen = entities(settings.get("people"))
    chosen = [e for e in chosen if e.split(".")[0] in ("person", "device_tracker")]
    if not chosen:
        chosen = sorted(e for e in states if e.startswith("person."))[:12]
    people = []
    for entity in chosen:
        found = states.get(entity)
        if not found:
            continue
        where = found.get("state") or ""
        people.append({"entity": entity, "name": name_of(entity, found), "home": where in ZONE_HOME,
                       "where": "" if where in ("home", "not_home") else where.replace("_", " "),
                       "since": _since(found.get("last_changed")), "picture": pictures.get(entity, ""),
                       "initial": (name_of(entity, found)[:1] or "?").upper()})
    if not people:
        return {"available": False, "reason": "noPeople"}
    people.sort(key=lambda p: (not p["home"], p["name"].lower()))
    return {"available": True, "people": people, "home": sum(p["home"] for p in people)}


def _since(stamp):
    from datetime import datetime
    try:
        return datetime.fromisoformat(str(stamp).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0


def picture_path(state):
    """The entity_picture of a person: a path on Home Assistant, never another host."""
    path = str(_attributes(state).get("entity_picture") or "")
    return path if path.startswith("/") and not path.startswith("//") else ""


# --- washing machine, dishwasher, dryer (104) ---

IDLE = {"off", "idle", "standby", "finished", "done", "ready", "end", "complete", "completed", "inactive",
        "not_running", "unavailable", "unknown", "", "0", "none", "stop", "stopped"}
DONE = {"finished", "done", "end", "complete", "completed", "ready"}


def _minutes_left(state, now):
    """A remaining-time sensor (min, h, s) or an end time (an ISO timestamp); None when neither."""
    value = number(state)
    if value is not None:
        unit = str(_attributes(state).get("unit_of_measurement") or "min").lower()
        factor = {"h": 60, "hours": 60, "s": 1 / 60, "sec": 1 / 60, "seconds": 1 / 60}.get(unit, 1)
        return max(0.0, value * factor)
    text = str((state or {}).get("state") or "")
    if re.match(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", text):
        return max(0.0, -_age(text, now) / 60)
    return None


def appliance(entity, state, now):
    left = _minutes_left(state, now)
    text = str((state or {}).get("state") or "").lower()
    if left is not None:
        running = left > 0
        done = not running
    else:
        running = text not in IDLE
        done = text in DONE
    return {"entity": entity, "name": name_of(entity, state), "running": running, "done": done,
            "minutesLeft": None if left is None else round(left),
            "endsAt": now + left * 60 if left else None, "state": "" if left is not None else text.replace("_", " ")}


def appliances_view(settings, states, configured, now=None):
    if not configured:
        return {"available": False, "reason": "noHomeAssistant"}
    chosen = entities(settings.get("appliances"), count=6)
    if not chosen:
        return {"available": False, "reason": "notSet"}
    now = time.time() if now is None else now
    out = [appliance(e, states.get(e), now) for e in chosen if states.get(e)]
    if not out:
        return {"available": False, "reason": "unavailable"}
    return {"available": True, "appliances": out, "running": sum(a["running"] for a in out)}


# --- parcels (105) ---

LIST_KEYS = ("packages", "parcels", "shipments", "enroute", "en_route", "delivery", "deliveries")
NAME_KEYS = ("friendly_name", "name", "title", "description", "sender", "tracking_number", "key")
STATUS_KEYS = ("status", "info_text", "info", "state", "delivery_status", "status_message")
WHEN_KEYS = ("expected_delivery", "planned_date", "delivery_date", "eta", "expected", "planned_from")


def _first(entry, keys):
    for k in keys:
        if entry.get(k) not in (None, ""):
            return str(entry[k])[:120]
    return ""


def parcels_of(entity, state):
    """A list attribute (17TRACK, PostNL, Parcel …) gives one row per parcel; else the sensor itself."""
    attributes = _attributes(state)
    for k in LIST_KEYS:
        found = attributes.get(k)
        if isinstance(found, list):
            return [{"name": _first(p, NAME_KEYS) or name_of(entity, state), "status": _first(p, STATUS_KEYS),
                     "when": _first(p, WHEN_KEYS)} for p in found if isinstance(p, dict)]
    value = number(state)
    if value is not None:
        return [{"name": name_of(entity, state), "count": int(value), "status": "", "when": ""}] if value else []
    text = str((state or {}).get("state") or "")
    if text in ("", "unknown", "unavailable", "none", "None"):
        return []
    return [{"name": name_of(entity, state), "status": text[:120], "when": ""}]


DELIVERED = re.compile(r"deliver|bezorgd|afgeleverd|zugestellt|geliefert|livr[ée]", re.I)


def parcels_view(settings, states, configured):
    if not configured:
        return {"available": False, "reason": "noHomeAssistant"}
    chosen = entities(settings.get("parcelEntities"), count=8)
    if not chosen:
        return {"available": False, "reason": "notSet"}
    if not any(states.get(e) for e in chosen):
        return {"available": False, "reason": "unavailable"}
    out = []
    for e in chosen:
        out += parcels_of(e, states.get(e))
    if settings.get("hideDelivered"):
        out = [p for p in out if not DELIVERED.search(str(p.get("status") or ""))]
    count = sum(p.get("count", 1) for p in out)
    return {"available": True, "parcels": out[:12], "count": count}
