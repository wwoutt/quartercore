# Headsets (tested on the HS80 MAX WIRELESS): lighting, equalizer, sidetone, noise cancelling, sleep, buttons
# Author: wwoutt (2026-11-10), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Requests copied from upstream static/js/headset.js and overview.js (user
# profiles, brightness, RGB profile); the server checks are in
# src/server/requests/requests.go.
# Modified by wwoutt, 2026-12-27: all headsets of OpenLinkHub, each with the settings it has

from PySide6.QtCore import Slot

from .devicepage import DevicePage, button_types, button_view, named, profile_order, sorted_ids
from .keyboard import hex_to_rgb, options, to_hex

# What each headset can do, by its web page. The device data can't tell: some
# drivers list choices (sidetone, mic LED) that they have no function for.
LIGHT, MIC_LED, SIDETONE, SLEEP, BATTERY = "light", "micLed", "sidetone", "sleep", "battery"
TEMPLATES = {
    "hs80maxW.html": {LIGHT, MIC_LED, SIDETONE, SLEEP, BATTERY},
    "hs80maxV2W.html": {LIGHT, MIC_LED, SIDETONE, SLEEP, BATTERY},
    "hs80rgb.html": {LIGHT},                                    # USB cable only
    "hs80rgbW.html": {LIGHT, MIC_LED, SLEEP, BATTERY},
    "hs55W.html": {SIDETONE, SLEEP, BATTERY},                   # no LEDs
    "virtuosoW.html": {LIGHT, MIC_LED, SLEEP, BATTERY},
    "virtuosoSEW.html": {LIGHT, MIC_LED, SLEEP, BATTERY},
    "virtuosorgbXTW.html": {LIGHT, MIC_LED, SIDETONE, SLEEP, BATTERY},
    "virtuosomaxW.html": {LIGHT, MIC_LED, SIDETONE, SLEEP, BATTERY},
    "voideliteW.html": {LIGHT, SIDETONE, BATTERY},
    "voidV2W.html": {LIGHT, SIDETONE, SLEEP, BATTERY},
}
EQ_MIN, EQ_MAX = -12, 12


def N_(text):
    """Marks a text for translation; it is translated where it is shown."""
    return text


# Names OpenLinkHub gives the sleep modes and switches, shown translated
SLEEP_NAMES = {0: N_("Off"), 1: N_("1 minute"), 5: N_("5 minutes"), 10: N_("10 minutes"),
               15: N_("15 minutes"), 30: N_("30 minutes"), 60: N_("1 hour")}
# Noise cancelling and the wheels of the VIRTUOSO MAX
NOISE_NAMES = {0: N_("Off"), 1: N_("On"), 2: N_("Transparency")}
WHEEL_NAMES = {1: N_("System volume"), 2: N_("Bluetooth volume")}


def headset_view(device):
    can = TEMPLATES.get(device.get("Template") or "", set())
    profile = device.get("DeviceProfile") or {}
    user_profiles = device.get("userProfiles") or {}
    return {
        "serial": device.get("serial") or "",
        "product": device.get("product") or "",
        "firmware": device.get("firmware") or "",
        # The wired HS80 RGB has no such field: it is there as long as it is plugged in
        "connected": bool(device.get("Connected", True)),
        "hasBattery": BATTERY in can,
        "hasLighting": LIGHT in can,
        "drivenBy": device.get("DrivenBy") or "OpenLinkHub",
        "battery": int(device.get("BatteryLevel") or 0),
        "userProfile": next((k for k, v in user_profiles.items() if v.get("Active")), ""),
        "userProfiles": profile_order(device),
        "brightness": int(profile.get("BrightnessSlider") or 0),
        "rgbModes": list(device.get("RGBModes") or []),
        "rgbMode": profile.get("RGBProfile") or "",
        "zones": [{"id": k, "name": z.get("Name") or "", "color": to_hex(z.get("Color"))}
                  for k, z in sorted_ids(profile.get("ZoneColors"))],
        "sleepModes": [{"value": o["value"], "name": SLEEP_NAMES.get(o["value"], o["name"])}
                       for o in options(device.get("SleepModes"))]
                      # On the USB cable a wireless headset doesn't go to sleep
                      if SLEEP in can and not device.get("Usb") else [],
        "sleepMode": int(profile.get("SleepMode") or 0),
        "hasMicLed": MIC_LED in can,
        "micLedOff": bool(profile.get("DisableMicIndicator")),
        "hasSidetone": SIDETONE in can,
        "sidetone": bool(profile.get("SideTone")),
        "sidetoneValue": int(profile.get("SideToneValue") or 0),
        "noiseModes": named(device.get("NoiseCancellations"), NOISE_NAMES) if "NoiseCancellation" in profile else [],
        "noiseMode": int(profile.get("NoiseCancellation") or 0),
        "wheelOptions": named(device.get("WheelOptions"), WHEEL_NAMES),
        "wheels": [{"id": 1, "name": N_("Left wheel"), "value": int(profile.get("LeftWheel") or 1)},
                   {"id": 2, "name": N_("Right wheel"), "value": int(profile.get("RightWheel") or 1)}]
                  if device.get("WheelOptions") else [],
        "equalizer": [{"id": k, "name": e.get("Name") or "", "value": int(round(float(e.get("Value") or 0)))}
                      for k, e in sorted_ids(profile.get("Equalizers"))],
        "buttons": button_view(device),
        "buttonTypes": button_types(device),
    }


def equalizer_body(serial, bands):
    """POST /api/headset/equalizer: all ten bands, clamped to -12..12 like the sliders."""
    return {"deviceId": serial,
            "equalizers": {str(int(k)): max(EQ_MIN, min(EQ_MAX, int(v))) for k, v in bands.items()}}


class Headset(DevicePage):
    """Changes for the open headset page; the data comes from backend.active."""
    page = "headset"
    button_path = "/api/headset/updateKeyAssignment"

    @Slot("QVariantMap")
    def setZoneColors(self, colors):
        zones = {}
        for z in self.backend.active.get("zones", []):
            rgb = hex_to_rgb(colors.get(str(z["id"]), z["color"]))
            if rgb:
                zones[str(z["id"])] = rgb
        self._send("/api/headset/zoneColors", {"colorZones": zones})

    @Slot(int)
    def setSleepMode(self, minutes):
        self._send("/api/headset/sleep", {"sleepMode": int(minutes)})

    @Slot(bool)
    def setMicLedOff(self, off):
        self._send("/api/headset/muteIndicator", {"muteIndicator": 1 if off else 0})

    @Slot(bool)
    def setSidetone(self, on):
        self._send("/api/headset/sidetone", {"sideTone": 1 if on else 0})

    @Slot(int)
    def setSidetoneValue(self, value):
        if not 0 <= value <= 100:
            self._problem(N_("Sidetone goes from 0 to 100 %"))
            return
        self._send("/api/headset/sidetoneValue", {"sideToneValue": int(value)})

    @Slot(int)
    def setNoiseMode(self, mode):
        # OpenLinkHub refuses it while sidetone is on, and the other way round
        self._send("/api/headset/anc", {"noiseCancellation": int(mode)})

    @Slot(int, int)
    def setWheel(self, wheel, option):
        if wheel in (1, 2) and option in (1, 2):
            self._send("/api/headset/wheelOption", {"wheelId": int(wheel), "wheelOption": int(option)})

    @Slot("QVariantMap")
    def setEqualizer(self, bands):
        current = {str(b["id"]): b["value"] for b in self.backend.active.get("equalizer", [])}
        current.update({str(k): v for k, v in bands.items()})
        if self.serial:
            self.backend._change("/api/headset/equalizer", equalizer_body(self.serial, current))

    @Slot()
    def resetEqualizer(self):
        self.setEqualizer({str(b["id"]): 0 for b in self.backend.active.get("equalizer", [])})
