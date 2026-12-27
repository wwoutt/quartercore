# Commander hubs, all-in-one coolers and motherboard fan headers: fans, pump, light, LED ports and
# screen (not tested on real ones)
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# OpenLinkHub keeps driving the cooler, with its own protection against overheating; this
# page only sends the choices its web pages send (static/js/overview.js). The server checks
# are in src/server/requests/requests.go and in the drivers in src/devices/.

from PySide6.QtCore import Slot

from .devicepage import DevicePage, profile_order, sorted_ids
from .keyboard import hex_to_rgb, to_hex


def N_(text):
    """Marks a text for translation; it is translated where it is shown."""
    return text


# What each web page can do. "lights": where the lights are listed (their own list, LED channels
# between the fans, or the fans and pump themselves); "rgbLabel": the label type of a light
KINDS = {
    "cc.html": {"lights": "own", "rgbLabel": 1, "bulkSpeed": True, "allLights": True},              # Commander Core
    "ccxt.html": {"lights": "own", "rgbLabel": 1, "bulkSpeed": True, "allLights": True},            # Core XT
    "cduo.html": {"lights": "own", "rgbLabel": 1, "bulkSpeed": True, "allLights": True},            # DUO
    "cpro.html": {"lights": "led", "rgbLabel": 0},                                                  # Commander PRO
    "cone.html": {"lights": "own", "allLights": True},                                              # Corsair ONE
    "elite.html": {"lights": "parts", "allLights": True},                                           # H100i-H150i
    "platinum.html": {"lights": "parts", "noCluster": True},
    # The oldest coolers: OpenLinkHub shows a list of effects, but its driver can't change them
    "hydro.html": {"lights": "", "noCluster": True, "noOpenRgb": True, "noProfiles": True},
    # Fan headers of the motherboard, when enableMotherboard is on in OpenLinkHub
    "motherboard.html": {"lights": "", "noCluster": True, "noOpenRgb": True, "noBrightness": True, "bulkSpeed": True},
}
TEMPLATES = tuple(KINDS)
NO_LABEL = "Set Label"

SENSOR_LIQUID, SENSOR_PROBE, SENSOR_PSU = 2, 4, 10
# These refuse a profile that follows a temperature probe of another device
CHECK_PROBE = ("cc.html", "ccxt.html", "cduo.html", "cpro.html", "platinum.html", "motherboard.html")
# These have no liquid sensor, so also refuse a liquid profile with a pump
NO_LIQUID = ("cpro.html", "motherboard.html")
# The header modes that leave a fan to the motherboard. In "BIOS" OpenLinkHub refuses a speed
# profile; in "Q-FAN" (ASUS) it takes one, but the motherboard keeps setting the speed
BOARD_MODES = ("BIOS", "Q-FAN")
# OpenLinkHub's own editor goes to 10, but its server refuses more than 2
SPEED_MIN, SPEED_MAX = 1.0, 2.0
DUO_LEDS_MAX = 50
LCD_CHANGES = {"mode": "/api/lcd", "rotation": "/api/lcd/rotation", "brightness": "/api/lcd/brightness"}


def limited(value, low, high):
    return max(low, min(high, value))


def label_of(channel):
    label = channel.get("label") or ""
    return "" if label == NO_LABEL else label


def is_pump(channel):
    return channel.get("description") in ("Pump", "AIO") or channel.get("label") == "Pump"


def by_bios(channel):
    return (channel.get("operatingModes") or {}).get(str(channel.get("headerMode"))) in BOARD_MODES


def takes_profile(channel, name):
    """False for a pump with fixed speeds that doesn't know this one: OpenLinkHub would silently
    put it on its slowest speed. Also for a fan the motherboard drives itself."""
    if by_bios(channel):
        return False
    modes = channel.get("PumpModes") or {}
    return not modes or name in modes.values()


def speed_choices(device, profiles):
    """The temperature profiles this device accepts; the others only give an error."""
    template = device.get("Template")
    pump = template not in NO_LIQUID and any(is_pump(c) for c in (device.get("devices") or {}).values())
    names = []
    for name, p in sorted((profiles or {}).items()):
        sensor, source = p.get("sensor"), str(p.get("device") or "")
        if (p.get("Hidden") or sensor == SENSOR_PSU or (sensor == SENSOR_LIQUID and not pump)
                or (template == "platinum.html" and p.get("linear"))
                or (sensor == SENSOR_PROBE and template in CHECK_PROBE and source != device.get("serial")
                    and not (source.startswith("i2c") and template != "platinum.html"))):
            continue
        names.append(name)
    return names


def channel_view(channel_id, channel, choices):
    modes = [name for _, name in sorted_ids(channel.get("PumpModes"))]
    current = channel.get("profile") or ""
    options = list(modes or choices)
    if current and current not in options:
        options.insert(0, current)
    return {
        "channelId": channel_id, "name": channel.get("name") or "", "label": label_of(channel),
        "pump": is_pump(channel), "hasSpeed": bool(channel.get("HasSpeed")), "rpm": int(channel.get("rpm") or 0),
        "temperature": (channel.get("temperatureString") or "") if channel.get("HasTemps") else "",
        "gpuRpm": int(channel.get("gpuRpm") or 0) if channel.get("HasGpuSpeed") else -1,
        "gpuTemperature": (channel.get("gpuTemperatureString") or "") if channel.get("HasGpuTemperatures") else "",
        "speedProfile": current, "speedChoices": options, "fixedSpeeds": bool(modes),
        "headerModes": [{"value": k, "name": name} for k, name in sorted_ids(channel.get("operatingModes"))],
        "headerMode": int(channel.get("headerMode") or 0), "byBios": by_bios(channel),
    }


def color_view(color):
    return {"color": to_hex(color), "temperature": float((color or {}).get("temperature") or 0)}


def light_channels(device, kind):
    if kind["lights"] == "own":
        return sorted_ids(device.get("rgbDevices"))
    channels = sorted_ids(device.get("devices"))
    if kind["lights"] == "led":
        return [(k, c) for k, c in channels if c.get("description") == "LED"]
    if kind["lights"] == "parts":
        # Some of these have a pump with light and fans without
        model = device.get("ActiveDevice") or {}
        return [(k, c) for k, c in channels if model.get("pumpLeds" if is_pump(c) else "fanLeds", 1)]
    return []


def light_view(channel_id, channel, profile, kind):
    own = ((profile.get("RGBOverride") or {}).get(str(channel_id)) or {}).get("0")
    duo = (profile.get("CommanderDuoOverride") or {}).get(str(channel_id))
    return {
        "channelId": channel_id, "name": channel.get("name") or "", "label": label_of(channel),
        "canLabel": "rgbLabel" in kind, "rgbProfile": channel.get("rgb") or "",
        "hasColors": own is not None, "ownColors": bool((own or {}).get("Enabled")),
        "start": color_view((own or {}).get("RGBStartColor")), "middle": color_view((own or {}).get("RGBMiddleColor")),
        "end": color_view((own or {}).get("RGBEndColor")),
        "speed": limited(float((own or {}).get("RgbModeSpeed") or SPEED_MIN), SPEED_MIN, SPEED_MAX),
        "hasProbe": "probeId" in channel, "probe": int(channel.get("probeId") or 0),
        "minTemp": float(channel.get("minTemp") or 0), "maxTemp": float(channel.get("maxTemp") or 0),
        "hasLeds": duo is not None, "ownLeds": bool((duo or {}).get("Enabled")),
        "leds": int((duo or {}).get("LedChannels") or 0),
    }


def port_view(device, profile):
    """The RGB hub and LED ports, where OpenLinkHub has to be told what is connected."""
    types = [{"value": int(t.get("Index") or 0), "name": t.get("Name") or ""}
             for t in device.get("ExternalLedDevice") or []]
    if types and all(t["value"] for t in types):
        types.insert(0, {"value": 0, "name": N_("None")})
    hubs = []
    if profile.get("ExternalHubs"):                 # Commander PRO: two ports
        hubs = [{"port": int(h.get("PortId") or 0), "type": int(h.get("ExternalHubDeviceType") or 0),
                 "amount": int(h.get("ExternalHubDeviceAmount") or 0)} for _, h in sorted_ids(profile["ExternalHubs"])]
    elif "ExternalHubDeviceType" in profile and not device.get("IsCase"):
        hubs = [{"port": 0, "type": int(profile.get("ExternalHubDeviceType") or 0),
                 "amount": int(profile.get("ExternalHubDeviceAmount") or 0)}]
    custom = profile.get("CustomLEDs") or {}
    return {
        "ledTypes": types, "hubs": hubs,
        "ledAmounts": [k for k, _ in sorted_ids(device.get("ExternalLedDeviceAmount"))],
        "ledPorts": [{"port": k, "name": name, "type": int(custom.get(str(k)) or 0)}
                     for k, name in sorted_ids(device.get("FreeLedPorts"))],
    }


def lcd_view(device, profile):
    def options(key):
        return [{"value": k, "name": v} for k, v in sorted_ids(device.get(key))]
    if not device.get("HasLCD") or not device.get("LCDModes"):
        return {}
    return {"modes": options("LCDModes"), "mode": int(profile.get("LCDMode") or 0),
            "rotations": options("LCDRotations"), "rotation": int(profile.get("LCDRotation") or 0),
            "levels": options("LCDBrightnessLevels"), "brightness": int(profile.get("LCDBrightness") or 0)}


def cooler_view(device, profiles=None):
    profile = device.get("DeviceProfile") or {}
    user_profiles = device.get("userProfiles") or {}
    kind = KINDS.get(device.get("Template"), {"lights": ""})
    choices = speed_choices(device, profiles)
    channels = [channel_view(k, c, choices) for k, c in sorted_ids(device.get("devices"))
                if c.get("description") != "LED"]
    return dict({
        "serial": device.get("serial") or "", "product": device.get("product") or "",
        "firmware": device.get("firmware") or "", "template": device.get("Template") or "",
        "userProfile": next((k for k, v in user_profiles.items() if v.get("Active")), ""),
        "userProfiles": profile_order(device), "hasProfiles": not kind.get("noProfiles"),
        "hasBrightness": not kind.get("noBrightness"), "brightness": int(profile.get("BrightnessSlider") or 0),
        "hasCluster": not kind.get("noCluster"), "cluster": bool(profile.get("RGBCluster")),
        "hasOpenRgb": not kind.get("noOpenRgb"), "openRgb": bool(profile.get("OpenRGBIntegration")),
        "hasGpuSource": "UseGpuTemperature" in profile, "gpuSource": bool(profile.get("UseGpuTemperature")),
        "speedChoices": choices, "channels": channels,
        "rgbModes": list(device.get("RGBModes") or []),
        "lights": [light_view(k, c, profile, kind) for k, c in light_channels(device, kind)],
        "probes": [{"value": k, "name": label_of(c) or c.get("name") or ""}
                   for k, c in sorted_ids(device.get("devices")) if c.get("IsTemperatureProbe")],
        "rails": [{"name": r.get("Name") or "", "volts": float(r.get("Value") or 0)}
                  for _, r in sorted_ids(device.get("RailVoltages"))],
        "lcd": lcd_view(device, profile),
    }, **port_view(device, profile))


class Cooler(DevicePage):
    """Changes for the open cooler page; the data comes from backend.active."""
    page = "cooler"
    kinds = KINDS

    def _active_changed(self):
        """No buttons here, so no lists of keys and macros to fetch."""

    @property
    def active(self):
        return self.backend.active if self.serial else {}

    @property
    def kind(self):
        return self.kinds.get(self.active.get("template"), {})

    def _find(self, group, channel):
        return next((c for c in self.active.get(group, []) if c["channelId"] == channel), None)

    def _one_by_one(self, path, bodies, message):
        """For devices that take one channel at a time."""
        self._steps([(path, body) for body in bodies], message)

    def _steps(self, steps, message):
        """Sends requests in turn: the next goes after the answer, and a failure stops them."""
        serial, waiting = self.serial, list(steps)

        def next_one(ok=True, data=None, error=""):
            if ok and waiting:
                path, body = waiting.pop(0)
                self.backend.api.post(path, dict({"deviceId": serial}, **body), next_one)
                return
            self.backend.notify.emit(message if ok else str((data or {}).get("message") or error), ok)
            if serial == self.serial:
                self.backend._load_active(serial)
        if serial and waiting:
            next_one()

    # --- fans and pump ---

    @Slot(int, str)
    def setSpeed(self, channel, profile):
        found = self._find("channels", channel)
        if found and found["hasSpeed"] and not found["byBios"] and profile in found["speedChoices"]:
            self._send("/api/speed", {"channelId": channel, "profile": profile})

    @Slot(str)
    def setAllSpeeds(self, profile):
        """Every fan the motherboard doesn't drive itself, and the pump unless it has fixed speeds."""
        ids = [c["channelId"] for c in self.active.get("channels", [])
               if c["hasSpeed"] and not c["fixedSpeeds"] and not c["byBios"]]
        if not ids or profile not in self.active["speedChoices"]:
            return
        if self.kind.get("bulkSpeed"):
            self._send("/api/speed", {"channelId": -1, "channelIds": ids, "profile": profile})
        else:
            self._one_by_one("/api/speed", [{"channelId": i, "profile": profile} for i in ids],
                             self.tr("Speed profile %1 set").replace("%1", profile))

    @Slot(int, int)
    def setHeaderMode(self, channel, mode):
        found = self._find("channels", channel)
        if found and any(m["value"] == mode for m in found["headerModes"]):
            self._send("/api/operatingMode", {"channelId": channel, "operatingMode": mode})

    @Slot(int, int, str)
    def setLabel(self, channel, light, label):
        """light 1: the label of a light, which some hubs keep apart from the fan's."""
        label = label.strip()
        if not label:
            self._problem(N_("A label can't be empty"))
            return
        kind = self.kind.get("rgbLabel", 0) if light else 0
        self._send("/api/label", {"channelId": channel, "deviceType": kind, "label": label})

    @Slot(bool)
    def setGpuSource(self, on):
        """Corsair ONE. OpenLinkHub always answers that this failed, so look at what it kept."""
        serial = self.serial
        if not serial:
            return

        def sent(ok, data, error):
            self.backend.api.get("/api/devices/" + serial, check)

        def check(ok, data, error):
            profile = (((data or {}).get("device") or {}).get("DeviceProfile")) or {}
            done = ok and bool(profile.get("UseGpuTemperature")) == on
            self.backend.notify.emit(self.tr("Done") if done else error or self.tr("Failed"), done)
            if serial == self.serial:
                self.backend._load_active(serial)
        self.backend.api.post("/api/temperatures/setLiquidTemperatureSource",
                              {"deviceId": serial, "mode": int(on)}, sent)

    # --- light ---

    @Slot(bool)
    def setCluster(self, on):
        self._send("/api/color/setCluster", {"mode": int(on)})

    @Slot(bool)
    def setOpenRgb(self, on):
        self._send("/api/color/setOpenRgbIntegration", {"mode": int(on)})

    @Slot(int, str)
    def setLight(self, channel, profile):
        if self._find("lights", channel):
            self._send("/api/color", {"channelId": channel, "profile": profile})

    @Slot(str)
    def setAllLights(self, profile):
        lights = self.active.get("lights", [])
        if self.kind.get("allLights"):
            self._send("/api/color", {"channelId": -1, "profile": profile})
        else:
            self._one_by_one("/api/color", [{"channelId": c["channelId"], "profile": profile} for c in lights],
                             self.tr("Effect %1 set").replace("%1", profile))

    @Slot(int, "QVariantMap")
    def setLightOptions(self, channel, form):
        """The dialog of one light; only the parts that changed are sent."""
        light = self._find("lights", channel)
        if light is None:
            return
        new = dict(light, **form)

        def changed(*keys):
            return any(new[k] != light[k] for k in keys)

        def color(part):
            rgb = hex_to_rgb(part["color"]) or hex_to_rgb("#000000")
            return dict(rgb, temperature=limited(float(part["temperature"]), 0, 105))
        if light["hasColors"] and changed("ownColors", "start", "middle", "end", "speed"):
            self._send("/api/color/setOverride", {
                "channelId": channel, "subDeviceId": 0, "enabled": bool(new["ownColors"]),
                "startColor": color(new["start"]), "middleColor": color(new["middle"]), "endColor": color(new["end"]),
                "speed": round(limited(float(new["speed"]), SPEED_MIN, SPEED_MAX), 1)})
        # OpenLinkHub can't take a sensor away again, only choose another one
        if light["hasProbe"] and new["probe"] and changed("probe", "minTemp", "maxTemp"):
            low, high = (limited(float(new[k]), 0, 100) for k in ("minTemp", "maxTemp"))
            if high <= low:
                self._problem(N_("The highest temperature has to be above the lowest"))
            else:
                self._send("/api/color/setTemperatureProbe", {
                    "channelId": channel, "subDeviceId": 0, "probeChannelId": int(new["probe"]),
                    "rgbMinTemp": low, "rgbMaxTemp": high})
        if light["hasLeds"] and changed("ownLeds", "leds"):
            self._send("/api/color/override/update", {
                "channelId": channel, "enabled": bool(new["ownLeds"]),
                "ledChannels": limited(int(new["leds"]), 0, DUO_LEDS_MAX)})

    # --- what is connected to the LED ports ---

    @Slot(int, int)
    def setHubType(self, port, kind):
        self._send("/api/hub/type", {"portId": port, "deviceType": kind})

    @Slot(int, int)
    def setHubAmount(self, port, amount):
        self._send("/api/hub/amount", {"portId": port, "deviceAmount": amount})

    @Slot(int, int)
    def setLedPort(self, port, kind):
        self._send("/api/argb", {"portId": port, "deviceType": kind})

    # --- screen on the pump ---

    @Slot(str, int)
    def setLcd(self, name, value):
        channel = self._lcd_channel()
        if name in LCD_CHANGES and channel is not None and self.active.get("lcd"):
            self._send(LCD_CHANGES[name], {"channelId": channel, name: value})

    def _lcd_channel(self):
        return next((c["channelId"] for c in self.active.get("channels", []) if c["pump"]), None)
