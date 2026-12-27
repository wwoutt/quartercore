# Lighting nodes, LT100, ST100, mouse mats, memory, separate screens and the NEXUS (not tested on real ones)
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Requests copied from upstream static/js/overview.js and headset.js; the server checks are in
# src/server/requests/requests.go and in the drivers in src/devices/.

from PySide6.QtCore import Slot

from .cooler import Cooler, lcd_view, light_view, port_view
from .devicepage import profile_order, sorted_ids
from .headset import equalizer_body
from .keyboard import hex_to_rgb, to_hex


def N_(text):
    """Marks a text for translation; it is translated where it is shown."""
    return text


# Where the zones of these devices are: columns and rows, then x, y, width and height of each zone.
# "effect": the only effect that shows the zones' own colours
STAND = {"key": "Stand", "effect": "stand", "size": (3, 4), "places": {
    1: (1, 0, 1, 1), 2: (0, 1, 1, 1), 3: (1, 1, 1, 1), 4: (2, 1, 1, 1), 5: (0, 2, 1, 1), 6: (2, 2, 1, 1),
    7: (0, 3, 1, 1), 8: (1, 3, 1, 1), 9: (2, 3, 1, 1)}}
MAT = {"key": "Stand", "effect": "mousepad", "size": (6, 3), "places": {
    1: (0, 0, 1, 3), 2: (4, 0, 1, 1), 3: (5, 0, 1, 3)}}
MAT_EDGE = {"key": "Mousepad", "effect": "mousepad", "size": (7, 5), "places": dict(
    [(n, (0, n - 1, 1, 1)) for n in range(1, 6)] + [(n, (n - 5, 4, 1, 1)) for n in range(6, 12)]
    + [(n, (6, 15 - n, 1, 1)) for n in range(12, 16)])}

# "lights": channels with an effect each; "effect": one effect for the whole device
KINDS = {
    "lncore.html": {"lights": "parts", "rgbLabel": 0, "allLights": True, "cluster": True},          # Lighting Node CORE
    "lnpro.html": {"lights": "parts", "rgbLabel": 0, "allLights": True},                            # Lighting Node PRO
    "lt100.html": {"lights": "parts", "rgbLabel": 0, "allLights": True, "cluster": True, "openRgb": True},
    "memory.html": {"lights": "parts", "rgbLabel": 0, "allLights": True, "cluster": True, "openRgb": True},
    "st100.html": {"effect": True, "cluster": True, "zones": STAND},
    "mm700.html": {"effect": True, "cluster": True, "openRgb": True, "zones": MAT},
    "mm800.html": {"effect": True, "cluster": True, "zones": MAT_EDGE},
    "xc7.html": {"effect": True},                                                                   # CPU block with a screen
    "nautilusLcd.html": {"noBrightness": True},
    "nexus.html": {"noBrightness": True, "noProfiles": True},
}
TEMPLATES = tuple(KINDS)
ALL_ZONES = 2                       # areaOption: 0 one zone, 1 its row, 2 everything
SPEEDS = [{"value": 0, "name": N_("Fast")}, {"value": 1, "name": N_("Normal")}, {"value": 2, "name": N_("Slow")}]


def zone_view(profile, zones):
    """The zones with their place as a share of the device's width and height."""
    if not zones:
        return []
    columns, rows = zones["size"]
    found = []
    for _, row in sorted_ids((profile.get(zones["key"]) or {}).get("row")):
        for zone_id, zone in sorted_ids(row.get("zones")):
            if zone_id in zones["places"]:
                x, y, width, height = zones["places"][zone_id]
                name = zone.get("name") or ""
                found.append({"id": zone_id, "name": "" if name.isdigit() else name.capitalize(),
                              "color": to_hex(zone.get("color")),
                              "x": x / columns, "y": y / rows, "width": width / columns, "height": height / rows})
    return sorted(found, key=lambda z: z["id"])


def hardware_view(device, profile):
    """The light the device shows by itself, when OpenLinkHub doesn't drive it."""
    if profile.get("HardwareLights"):               # LT100, with settings for each
        lights = [{
            "value": k, "name": h.get("name") or "", "colors": 0 if h.get("noColor") else 1 if h.get("singleColor") else 2,
            "start": to_hex(h.get("startColor")), "end": to_hex(h.get("endColor")),
            "canAlternate": bool(h.get("canAlternate")), "alternate": bool(h.get("alternate")),
            "hasDirection": bool(h.get("hasDirection")), "direction": int(h.get("direction") or 0),
            "hasSpeed": bool(h.get("hasSpeed")), "speed": int(h.get("speed") or 0),
        } for k, h in sorted_ids(profile["HardwareLights"])]
        return {"hardwareLights": lights, "hardwareLight": int(profile.get("HardwareLight") or 0), "hardwareOptions": True}
    return {"hardwareLights": [{"value": k, "name": name} for k, name in sorted_ids(device.get("HardwareModes"))],
            "hardwareLight": int(profile.get("HardwareMode") or 0), "hardwareOptions": False}


def screen_view(device, profile):
    """The screens of the NEXUS, which are chosen by a text."""
    if device.get("Template") != "nexus.html":
        return {"screens": [], "screen": ""}
    found = ((device.get("LCDProfiles") or {}).get("profiles")) or {}
    screens = [{"value": k, "name": p.get("name") or k} for k, p in sorted(found.items()) if k != "default"]
    current = profile.get("LCDMode") or ""
    if current and not any(s["value"] == current for s in screens):
        screens.append({"value": current, "name": N_("Temperature of a cooler")})       # "<serial>;<channel>"
    return {"screens": screens, "screen": current}


def module_view(channel):
    """What the memory module is; other lights have no such data, and always a light."""
    parts = ["DDR%d" % channel["memoryType"] if channel.get("memoryType") else "", channel.get("sku") or "",
             (channel.get("temperatureString") or "") if channel.get("temperature") else ""]
    return {"detail": " · ".join(p for p in parts if p), "hasLight": bool(channel.get("ledChannels", 1))}


def light_device_view(device):
    profile = device.get("DeviceProfile") or {}
    user_profiles = device.get("userProfiles") or {}
    kind = KINDS.get(device.get("Template"), {})
    zones = kind.get("zones") or {}
    return dict({
        "serial": device.get("serial") or "", "product": device.get("SkuLine") or device.get("product") or "",
        "firmware": device.get("firmware") or "", "template": device.get("Template") or "",
        "temperature": (device.get("temperatureString") or "") if device.get("Temperature") else "",
        "userProfile": next((k for k, v in user_profiles.items() if v.get("Active")), ""),
        "userProfiles": profile_order(device), "hasProfiles": not kind.get("noProfiles"),
        "hasBrightness": not kind.get("noBrightness"), "brightness": int(profile.get("BrightnessSlider") or 0),
        "hasCluster": bool(kind.get("cluster")), "cluster": bool(profile.get("RGBCluster")),
        "hasOpenRgb": bool(kind.get("openRgb")), "openRgb": bool(profile.get("OpenRGBIntegration")),
        "rgbModes": list(device.get("RGBModes") or []),
        "hasEffect": bool(kind.get("effect")), "rgbProfile": profile.get("RGBProfile") or "",
        "lights": [dict(light_view(k, c, profile, kind), **module_view(c)) for k, c in sorted_ids(device.get("devices"))]
        if kind.get("lights") else [],
        "zones": zone_view(profile, zones), "zoneEffect": zones.get("effect", ""),
        "equalizer": [{"id": k, "name": e.get("Name") or "", "value": int(round(float(e.get("Value") or 0)))}
                      for k, e in sorted_ids(profile.get("Equalizers"))],
        "lcd": {} if device.get("Template") == "nexus.html" else lcd_view(device, profile),
        "speeds": SPEEDS,
    }, **port_view(device, profile), **hardware_view(device, profile), **screen_view(device, profile))


class LightDevice(Cooler):
    """Changes for the open lighting page: what the coolers share, plus zones and the device's own light."""
    page = "light"
    kinds = KINDS

    @Slot(int, str)
    def setZone(self, zone, color):
        """Colours one zone, or all with zone 0, and shows it: another effect hides the zones' colours."""
        active, rgb = self.active, hex_to_rgb(color)
        ids = [z["id"] for z in active.get("zones", [])]
        if not ids or not rgb or (zone and zone not in ids):
            return
        steps = [("/api/misc/color", {"areaId": zone or ids[0], "areaOption": 0 if zone else ALL_ZONES, "color": rgb}),
                 # OpenLinkHub forgets the colour at the next start without this
                 ("/api/keyboard/profile/save", {"keyboardProfileName": "0", "new": False})]
        if active["rgbProfile"] != active["zoneEffect"]:
            steps.append(("/api/color", {"channelId": 0, "profile": active["zoneEffect"]}))
        self._steps(steps, self.tr("Colour set"))

    @Slot("QVariantMap")
    def setEqualizer(self, bands):
        current = {str(b["id"]): b["value"] for b in self.active.get("equalizer", [])}
        if current:
            current.update({str(k): v for k, v in bands.items()})
            self._send("/api/headset/equalizer", equalizer_body(self.serial, current))

    @Slot(int)
    def setHardwareLight(self, value):
        active = self.active
        if not any(h["value"] == value for h in active.get("hardwareLights", [])) or value == active["hardwareLight"]:
            return              # the lighting nodes call the same choice again an error
        self._send("/api/devices/setHardwareLight" if active["hardwareOptions"] else "/api/color/hardware",
                   {"hardwareLight": value})

    @Slot(int, "QVariantMap")
    def setHardwareOptions(self, value, form):
        light = next((h for h in self.active.get("hardwareLights", []) if h["value"] == value), None)
        if light is None or not self.active["hardwareOptions"]:
            return
        new = dict(light, **form)
        self._send("/api/devices/setHardwareLights", {
            "keyId": value, "startColor": hex_to_rgb(new["start"]), "endColor": hex_to_rgb(new["end"]),
            "alternateColors": bool(new["alternate"]), "direction": int(new["direction"]), "speed": int(new["speed"])})

    @Slot(str)
    def setScreen(self, name):
        if any(s["value"] == name for s in self.active.get("screens", [])) and name != self.active["screen"]:
            self._send("/api/lcd/profile", {"profile": name})

    def _lcd_channel(self):
        return 0                    # the screen is the device itself
