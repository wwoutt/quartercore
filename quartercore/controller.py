# Controllers (SCUF ENVISION PRO): vibration, sticks, triggers, light and buttons (not tested on a real one)
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Requests copied from upstream static/js/controller.js; the server checks are in
# src/server/requests/requests.go. The ENVISION PRO and its V2, on the cable or
# wireless, all use the same web page.

from PySide6.QtCore import Slot

from .devicepage import DevicePage, button_types, button_view, named, profile_order, sorted_ids
from .headset import SLEEP_NAMES
from .keyboard import hex_to_rgb, key_list, to_hex


def N_(text):
    """Marks a text for translation; it is translated where it is shown."""
    return text


TEMPLATES = ("scufenvisionproW.html",)

STICK_MODES = {0: N_("None"), 1: N_("Mouse"), 2: N_("Thumbstick")}
SENSITIVITY_MIN, SENSITIVITY_MAX = 5, 50
DEAD_ZONE_MIN, DEAD_ZONE_MAX = 2, 15
# The parts with a curve, by the number OpenLinkHub gives them
ANALOG = {0: N_("Left thumbstick"), 1: N_("Right thumbstick"), 2: N_("Left trigger"), 3: N_("Right trigger")}
SIDES = ("Left", "Right")


def limited(value, low, high):
    return max(low, min(high, int(value)))


def controller_view(device):
    profile = device.get("DeviceProfile") or {}
    user_profiles = device.get("userProfiles") or {}
    usb = bool(device.get("Usb"))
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
        "brightness": int(profile.get("BrightnessSlider") or 0),
        "rgbModes": list(device.get("RGBModes") or []),
        "rgbMode": profile.get("RGBProfile") or "",
        "zones": [{"id": str(k), "name": z.get("Name") or "", "color": to_hex(z.get("Color"))}
                  for k, z in sorted_ids(profile.get("ZoneColors"))],
        # On the cable the controller doesn't go to sleep
        "sleepModes": [] if usb else named(device.get("SleepModes"), SLEEP_NAMES),
        "sleepMode": int(profile.get("SleepMode") or 0),
        "vibration": [int(profile.get(side + "VibrationValue") or 0) for side in SIDES],
        "stickModes": named(device.get("ThumbStickModes"), STICK_MODES),
        "sticks": [{"id": i, "mode": int(profile.get(side + "ThumbStickMode") or 0),
                    "x": int(profile.get(side + "ThumbStickSensitivityX") or SENSITIVITY_MIN),
                    "y": int(profile.get(side + "ThumbStickSensitivityY") or SENSITIVITY_MIN),
                    "invert": bool(profile.get(side + "ThumbStickInvertY"))} for i, side in enumerate(SIDES)],
        "analog": [{"id": k, "name": ANALOG.get(k, str(k)),
                    "min": int(a.get("DeadZoneMin") or 0), "max": int(a.get("DeadZoneMax") or 0),
                    "points": [{"x": int(p.get("x") or 0), "y": int(p.get("y") or 0)}
                               for _, p in sorted_ids(a.get("points"))]}
                   for k, a in sorted_ids(profile.get("AnalogData"))],
        "buttons": [b for b in button_view(device) if b["keyId"] != 1],     # as the web page: not the A button
        "buttonTypes": button_types(device),
    }


class Controller(DevicePage):
    """Changes for the open controller page; the data comes from backend.active."""
    page = "controller"
    button_path = "/api/controller/updateKeyAssignment"
    value_paths = DevicePage.value_paths + (("4", "/api/input/controller", key_list),)

    @Slot("QVariantMap")
    def setZoneColors(self, colors):
        rgb = {z["id"]: hex_to_rgb(colors.get(z["id"], z["color"])) for z in self.backend.active.get("zones", [])}
        self._send("/api/controller/zoneColors", {"colorZones": {k: c for k, c in rgb.items() if c}})

    @Slot(int)
    def setSleep(self, minutes):
        self._send("/api/controller/sleep", {"sleepMode": int(minutes)})

    @Slot(int, int)
    def setVibration(self, module, value):
        """The controller vibrates for a moment as a test."""
        if module in (0, 1):
            self._send("/api/controller/vibration", {"vibrationModule": module, "vibrationValue": limited(value, 0, 100)})

    @Slot(int, "QVariantMap")
    def setStick(self, stick, form):
        """Everything of one stick together, as OpenLinkHub wants it."""
        saved = next((s for s in self.backend.active.get("sticks", []) if s["id"] == stick), None)
        if saved is None:
            return
        form = dict(saved, **form)
        self._send("/api/controller/emulation", {
            "emulationDevice": stick, "emulationMode": limited(form["mode"], 0, 2),
            "sensitivityX": limited(form["x"], SENSITIVITY_MIN, SENSITIVITY_MAX),
            "sensitivityY": limited(form["y"], SENSITIVITY_MIN, SENSITIVITY_MAX),
            "invertYAxis": bool(form["invert"])})

    @Slot(int, "QVariantList", int, int)
    def setAnalog(self, part, points, low, high):
        """Curve and dead zones. OpenLinkHub overwrites point by point, so their number has to stay the same."""
        saved = next((a for a in self.backend.active.get("analog", []) if a["id"] == part), None)
        if saved is None or not points or len(points) != len(saved["points"]):
            return
        self._send("/api/controller/setGraph", {
            "analogDevice": part, "deadZoneMin": limited(low, DEAD_ZONE_MIN, DEAD_ZONE_MAX),
            "deadZoneMax": limited(high, DEAD_ZONE_MIN, DEAD_ZONE_MAX),
            "curveData": [{"x": limited(p["x"], 0, 100), "y": limited(p["y"], 0, 100)} for p in points]})
