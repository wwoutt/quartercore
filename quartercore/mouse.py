# Mice: DPI stages, lighting, sensor settings, gestures, sleep and buttons (not tested on a real mouse)
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Requests copied from upstream static/js/mouse.js and overview.js; the server
# checks are in src/server/requests/requests.go. All mice share one page in
# Quartercore; OpenLinkHub has 39, which differ in the settings they show.

from PySide6.QtCore import Slot

from .devicepage import DevicePage, button_types, button_view, named, profile_order, sorted_ids
from .headset import SLEEP_NAMES
from .keyboard import hex_to_rgb, options, to_hex

# What each mouse can do, by its web page. The device data can't tell: many
# drivers list settings that they have no function for.
#   light: effect and zone colours    dpi: one colour for the DPI light
#   stages: a colour per DPI stage    sniper: a colour for the sniper button
#   share: RGB cluster and OpenRGB    response: button response optimization
TEMPLATES = {name + ".html": set(can.split()) for name, can in {
    "darkcorergbproW": "light brightness dpi share angle response sleep",
    "darkcorergbproseW": "light brightness dpi share angle response sleep",
    "darkcorergbseW": "light brightness dpi sniper angle sleep",
    "darkstarW": "light brightness dpi share angle response sleep lift gestures",
    "glaivergb": "light brightness share angle lift",
    "glaivergbpro": "light brightness dpi sniper share angle",
    "harpoonV2W": "light brightness stages share angle response sleep lift",
    "harpoonW": "light brightness stages share angle response sleep",
    "harpoonrgbpro": "light brightness stages",
    "ironclaw": "light brightness dpi share angle",
    "ironclawSEW": "light brightness dpi share angle response sleep lift",
    "ironclawW": "light brightness dpi share angle response sleep",
    "katarpro": "light brightness stages response",
    "katarproW": "brightness stages response sleep",
    "katarproxt": "light brightness stages response",
    "m55": "brightness stages angle response",
    "m55W": "brightness stages angle response sleep",
    "m55rgbpro": "light brightness stages share left",
    "m65prorgb": "light brightness stages share angle lift",
    "m65rgbelite": "light brightness stages share angle response",
    "m65rgbultra": "light brightness stages share angle response lift gestures",
    "m65rgbultraW": "light brightness stages share angle response sleep lift gestures",
    "m75": "light brightness stages angle response lift left",
    "m75AirW": "brightness stages angle response sleep lift",
    "m75W": "light brightness stages angle response sleep lift left",
    "nightsabreW": "light brightness dpi share angle response sleep lift",
    "nightswordrgb": "light brightness dpi sniper share angle",
    "nightswordv2W": "light brightness stages share angle sleep lift ripple motion surface",
    "sabreprocs": "stages angle response",
    "sabrergbpro": "light brightness dpi sniper share angle response",
    "sabrergbproW": "light brightness stages share angle response sleep lift",
    "sabrev2proW": "angle sleep lift ripple motion",
    "sabrev3proW": "stages angle sleep lift ripple motion surface",
    "scimitar": "light brightness stages share angle",
    "scimitarEliteW": "light brightness stages share angle response sleep lift",
    "scimitarEliteWSE": "light brightness stages share angle response sleep lift",
    "scimitarprorgb": "light brightness stages share angle lift",
    "scimitarrgb": "light brightness stages share angle lift",
    "scimitarrgbelite": "light brightness stages share angle lift",
}.items()}

TILT_MIN, TILT_MAX = 10, 80


def N_(text):
    """Marks a text for translation; it is translated where it is shown."""
    return text


# Words OpenLinkHub uses in its choices, shown translated
WORDS = (N_("Disabled"), N_("Enabled"), N_("Ultra Low"), N_("Low"), N_("Medium"), N_("High"), N_("Calibrated"),
         N_("Not Set"), N_("Default"), N_("Extreme"), N_("Very Fast"), N_("Fast"), N_("Normal"))

# The switches: feature, name, field of the device profile, request, key in the request
SWITCHES = (
    ("angle", N_("Angle snapping"), "AngleSnapping", "/api/mouse/angleSnapping", "angleSnapping"),
    ("response", N_("Button response optimization"), "ButtonOptimization", "/api/mouse/buttonOptimization",
     "buttonOptimization"),
    ("ripple", N_("Ripple control"), "RippleControl", "/api/mouse/rippleControl", "rippleControl"),
    ("motion", N_("Motion sync"), "MotionSync", "/api/mouse/motionSync", "motionSync"),
    ("left", N_("Left-hand mode"), "LeftHandMode", "/api/mouse/leftHandMode", "leftHandMode"),
    ("cluster", N_("Part of the RGB cluster"), "RGBCluster", "/api/color/setCluster", "mode"),
    ("openrgb", N_("Control by OpenRGB"), "OpenRGBIntegration", "/api/color/setOpenRgbIntegration", "mode"),
)
# The choices: name, list of the device, field of the device profile, request, key in the request
CHOICES = {
    "polling": (N_("Polling rate"), "PollingRates", "PollingRate", "/api/mouse/pollingRate", "pollingRate"),
    "sleep": (N_("Sleep after"), "SleepModes", "SleepMode", "/api/mouse/sleep", "sleepMode"),
    "lift": (N_("Lift height"), "LiftHeights", "LiftHeight", "/api/mouse/liftHeight", "liftHeight"),
    "surface": (N_("Surface"), "SurfaceSelections", "SurfaceSelection", "/api/mouse/surfaceSelection",
                "surfaceSelection"),
    "buttonResponse": (N_("Button response"), "ButtonOptimizations", "ButtonOptimization",
                       "/api/mouse/buttonOptimization", "buttonOptimization"),
}


def mouse_view(device):
    template = device.get("Template") or ""
    can = TEMPLATES.get(template, set())
    profile = device.get("DeviceProfile") or {}
    user_profiles = device.get("userProfiles") or {}
    usb = bool(device.get("Usb"))
    shown = set(can)
    if "share" in can:
        shown |= {"cluster", "openrgb"}
    # The polling rate can only change on the cable; there a mouse doesn't go to sleep. The
    # SABRE V2 PRO always shows its sleep timer
    if usb:
        shown.add("polling")
        if template != "sabrev2proW.html":
            shown.discard("sleep")
    if device.get("ButtonOptimizations"):           # GLAIVE RGB: a list instead of a switch
        shown.add("buttonResponse")
    choices = []
    for key, (name, listed, field, _path, _key) in CHOICES.items():
        if key in shown and device.get(listed):
            values = named(device[listed], SLEEP_NAMES) if key == "sleep" else options(device[listed])
            choices.append({"key": key, "name": name, "options": values, "value": int(profile.get(field) or 0)})
    left_handed = "left" in can and bool(profile.get("LeftHandMode"))
    main_button = 2 if left_handed else 1           # the click itself can't be reassigned
    return {
        "serial": device.get("serial") or "",
        "product": device.get("product") or "",
        "firmware": device.get("firmware") or "",
        "connected": bool(device.get("Connected", True)),
        "drivenBy": device.get("DrivenBy") or "OpenLinkHub",
        "hasBattery": "BatteryLevel" in device,
        "battery": int(device.get("BatteryLevel") or 0),
        "usb": usb,
        "userProfile": next((k for k, v in user_profiles.items() if v.get("Active")), ""),
        "userProfiles": profile_order(device),
        "hasBrightness": "brightness" in can,
        "brightness": int(profile.get("BrightnessSlider") or 0),
        "hasLighting": "light" in can,
        "rgbModes": list(device.get("RGBModes") or []),
        "rgbMode": profile.get("RGBProfile") or "",
        "zones": zone_view(can, profile),
        "minDpi": int(device.get("MinDPI") or 100),
        "maxDpi": int(device.get("MaxDPI") or 100),
        "stages": [{"id": k, "name": p.get("name") or "", "value": int(p.get("Value") or 0),
                    "sniper": bool(p.get("Sniper")),
                    "color": to_hex(p.get("Color")) if "stages" in can else ""}
                   for k, p in sorted_ids(profile.get("Profiles"))],
        "switches": [{"key": key, "name": name, "on": bool(profile.get(field))}
                     for key, name, field, _path, _key in SWITCHES if key in shown],
        "choices": choices,
        "hasGestures": "gestures" in can,
        "gestures": bool(profile.get("MultiGesture")),
        "tilts": [{"id": k, "name": t.get("Name") or "", "value": int(t.get("Value") or 0)}
                  for k, t in sorted_ids(profile.get("Tilts"))] if "gestures" in can else [],
        "buttons": [b for b in button_view(device) if b["keyId"] != main_button],
        "buttonTypes": button_types(device),
    }


def zone_view(can, profile):
    """The colours saved together: the zones, the DPI light and the sniper button."""
    if "light" not in can:
        return []
    zones = [{"id": str(k), "name": z.get("Name") or "", "color": to_hex(z.get("Color"))}
             for k, z in sorted_ids(profile.get("ZoneColors"))]
    if "dpi" in can:
        zones.append({"id": "dpi", "name": N_("DPI"), "color": to_hex(profile.get("DPIColor"))})
    if "sniper" in can:
        zones.append({"id": "sniper", "name": N_("Sniper"), "color": to_hex(profile.get("SniperColor"))})
    return zones


class Mouse(DevicePage):
    """Changes for the open mouse page; the data comes from backend.active."""
    page = "mouse"
    button_path = "/api/mouse/updateKeyAssignment"

    @Slot("QVariantMap", "QVariantMap")
    def setStages(self, values, colors):
        """DPI and colour of the changed stages: two requests, as the web page has two buttons."""
        active = self.backend.active
        stages = {str(s["id"]): s for s in active.get("stages", [])}
        low, high = active.get("minDpi", 100), active.get("maxDpi", 100)
        changed = {k: max(low, min(high, int(v))) for k, v in values.items() if k in stages}
        if changed:
            self._send("/api/mouse/dpi", {"stages": dict({k: s["value"] for k, s in stages.items()}, **changed)})
        if any(k in stages for k in colors):
            rgb = {k: hex_to_rgb(colors.get(k, s["color"])) for k, s in stages.items()}
            self._send("/api/mouse/dpiColors", {"colorZones": {k: c for k, c in rgb.items() if c}})

    @Slot("QVariantMap")
    def setZoneColors(self, colors):
        rgb = {z["id"]: hex_to_rgb(colors.get(z["id"], z["color"])) for z in self.backend.active.get("zones", [])}
        body = {"colorZones": {k: c for k, c in rgb.items() if c and k.isdigit()}}
        if rgb.get("dpi"):
            body["colorDpi"] = rgb["dpi"]
        if rgb.get("sniper"):
            body.update(colorSniper=rgb["sniper"], isSniper=True)
        self._send("/api/mouse/zoneColors", body)

    @Slot(str, bool)
    def setSwitch(self, key, on):
        for name, _label, _field, path, body_key in SWITCHES:
            if name == key:
                self._send(path, {body_key: 1 if on else 0})

    @Slot(str, int)
    def setChoice(self, key, value):
        if key in CHOICES:
            self._send(CHOICES[key][3], {CHOICES[key][4]: int(value)})

    @Slot(bool, "QVariantMap")
    def setGestures(self, on, tilts):
        """OpenLinkHub wants all four angles together with the switch."""
        body = {str(t["id"]): max(TILT_MIN, min(TILT_MAX, int(tilts.get(str(t["id"]), t["value"]))))
                for t in self.backend.active.get("tilts", [])}
        self._send("/api/mouse/gestures", {"multiGestures": 1 if on else 0, "zoneTilts": body})
