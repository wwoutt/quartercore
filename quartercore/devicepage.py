# What the headset, mouse and controller pages share: buttons, user profiles, effect and brightness
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later
# Modified by wwoutt, 2026-12-27: controllers, whose button numbers don't fit in an int
#
# Taken out of headset.py; requests copied from upstream static/js/headset.js,
# mouse.js and overview.js.

from PySide6.QtCore import Property, QObject, Signal, Slot

from .keyboard import key_list


def N_(text):
    """Marks a text for translation; it is translated where it is shown."""
    return text


# Assignment types (KeyAssignmentTypes); a global profile is chosen by a text, the others by a number
GLOBAL_PROFILE = 23
BUTTON_TYPES = {0: N_("None"), 1: N_("Media keys"), 2: N_("DPI"), 3: N_("Keyboard"),
                4: N_("Controller"), 8: N_("Sniper"), 9: N_("Mouse"),
                10: N_("Macro"), 11: N_("Profile switch"),
                GLOBAL_PROFILE: N_("Global profile")}


def sorted_ids(mapping):
    return sorted((int(k), v) for k, v in (mapping or {}).items())


def named(mapping, names):
    return [{"value": k, "name": names.get(k, v)} for k, v in sorted_ids(mapping)]


def profile_order(device):
    user_profiles = device.get("userProfiles") or {}
    order = [p for p in device.get("profileOrder") or [] if p in user_profiles]
    return order + sorted(p for p in user_profiles if p not in order)


def button_view(device):
    buttons = []
    for key_id, b in sorted_ids(device.get("KeyAssignment")):
        kind = int(b.get("actionType") or 0)
        buttons.append({
            "keyId": key_id, "name": b.get("name") or "",
            "enabled": bool(b.get("default")), "pressAndHold": bool(b.get("actionHold")),
            "onRelease": bool(b.get("onRelease")), "type": kind,
            "value": b.get("deviceId") or "" if kind == GLOBAL_PROFILE else int(b.get("actionCommand") or 0),
        })
    return buttons


def button_types(device):
    return named(device.get("KeyAssignmentTypes"), BUTTON_TYPES)


def global_profiles(data):
    # An OpenLinkHub from before the applications (November 2026) has no such list
    if not isinstance(data, dict):
        return []
    return [{"value": str(k), "name": p.get("applicationName") or str(k)} for k, p in sorted(data.items())]


def button_body(serial, key_id, form):
    """The assignment as .saveKeyAssignment in headset.js and mouse.js sends it."""
    body = {
        "deviceId": serial, "keyIndex": int(key_id),
        "enabled": bool(form.get("enabled")), "pressAndHold": bool(form.get("pressAndHold")),
        "keyAssignmentType": int(form.get("type") or 0), "onRelease": bool(form.get("onRelease")),
    }
    if body["keyAssignmentType"] == GLOBAL_PROFILE:
        body["keyAssignmentValueString"] = str(form.get("value") or "")
    else:
        body["keyAssignmentValue"] = int(form.get("value") or 0)
    return body


class DevicePage(QObject):
    """Changes every page with buttons and profiles can make; the data comes from backend.active."""
    page = ""                   # the page kind this object belongs to
    button_path = ""            # where the button assignments go
    value_paths = (("1", "/api/input/media", key_list), ("3", "/api/input/keyboard", key_list),
                   ("9", "/api/input/mouse", key_list))
    valuesChanged = Signal()

    def __init__(self, backend, parent=None):
        super().__init__(parent or backend)
        self.backend = backend
        self._loaded_for = ""
        self._values = {}
        backend.activeChanged.connect(self._active_changed)

    @Property("QVariantMap", notify=valuesChanged)
    def buttonValues(self):
        """Choices for a button assignment by type: media keys, keys, mouse buttons, macros."""
        return self._values

    def _active_changed(self):
        serial = self.serial
        if serial == self._loaded_for:
            return
        self._loaded_for = serial
        self._values = {}
        self.valuesChanged.emit()
        if not serial:
            return
        for kind, path, convert in self.value_paths:
            self.backend.api.get(path, self._store(kind, serial, convert))
        self.backend.api.get("/api/macro/", self._store("10", serial, lambda d: [
            {"value": int(m.get("id", k)), "name": m.get("name") or ""}
            for k, m in sorted((d or {}).items(), key=lambda kv: int(kv[0]))]))
        if any(t["value"] == GLOBAL_PROFILE for t in self.backend.active.get("buttonTypes", [])):
            self.backend.api.get("/api/application/manualProfiles", self._store(str(GLOBAL_PROFILE), serial, global_profiles))

    def _store(self, kind, serial, convert):
        def done(ok, data, error):
            if ok and serial == self._loaded_for:
                self._values = dict(self._values, **{kind: convert(data.get("data"))})
                self.valuesChanged.emit()
        return done

    @property
    def serial(self):
        active = self.backend.active
        return active.get("serial", "") if active.get("page") == self.page else ""

    def _send(self, path, body, method="post"):
        if self.serial:
            self.backend._change(path, dict({"deviceId": self.serial}, **body), method)

    def _problem(self, text):
        self.backend.notify.emit(self.tr(text), False)

    @Slot(str)
    def setRgbMode(self, mode):
        # The web page sends channel 0 with the profile (value "0;<mode>")
        self._send("/api/color", {"channelId": 0, "profile": mode})

    @Slot(int)
    def setBrightness(self, value):
        self._send("/api/brightness/gradual", {"brightness": max(0, min(100, int(value)))})

    @Slot(float, "QVariantMap")         # float: the highest controller button is 2147483648, past a Qt int
    def setButton(self, key_id, form):
        if form.get("onRelease") and form.get("pressAndHold"):
            self._problem(N_("Press and hold doesn't work together with \"on release\""))
            return
        if self.serial:
            self.backend._change(self.button_path, button_body(self.serial, key_id, form))

    # --- user profiles ---

    @Slot(str)
    def setUserProfile(self, name):
        self._send("/api/userProfile/change", {"userProfileName": name})

    @Slot(str)
    def saveUserProfile(self, name):
        name = name.strip()
        if len(name) < 3:
            self._problem(N_("A profile name needs at least 3 characters"))
            return
        if not name.isascii() or not name.isalnum():
            self._problem(N_("Use only letters and digits"))
            return
        self._send("/api/userProfile", {"userProfileName": name}, "put")

    @Slot(str)
    def deleteUserProfile(self, name):
        if name == "default":
            self._problem(N_("The default profile can't be deleted"))
            return
        self._send("/api/userProfile/delete", {"userProfileName": name}, "delete")
