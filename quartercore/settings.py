# User settings and autostart
# Author: wwoutt (2026-11-10), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Settings live in ~/.config/Quartercore/Quartercore.conf (QSettings).
# Autostart is a desktop entry in ~/.config/autostart, the XDG standard that
# KDE Plasma, GNOME and others read at login.
# Modified by wwoutt, 2026-12-27: kiosk screen, night mode and desktop warnings

import os
import re
import shutil
import sys
from pathlib import Path

from PySide6.QtCore import Property, QObject, QSettings, Signal

from .api import DEFAULT_URL

TIME = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
AUTOSTART_NAME = "quartercore.desktop"


def config_home():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")


def autostart_file():
    return config_home() / "autostart" / AUTOSTART_NAME


def launch_command():
    """The command that starts this installation of Quartercore."""
    installed = shutil.which("quartercore") or str(Path.home() / ".local/bin/quartercore")
    if os.access(installed, os.X_OK):
        return installed
    package_parent = Path(__file__).resolve().parent.parent
    return "sh -c 'cd \"%s\" && exec \"%s\" -m quartercore \"$@\"' quartercore" % (package_parent, sys.executable)


class Settings(QObject):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.store = QSettings("Quartercore", "Quartercore")

    def _get(self, key, default, kind=str):
        value = self.store.value(key, default)
        if kind is bool:
            return value in (True, "true", "1", 1)
        return kind(value)

    def _set(self, key, value):
        if self.store.contains(key) and self._get(key, value, type(value)) == value:
            return
        self.store.setValue(key, value)
        self.store.sync()
        self.changed.emit()

    def _number(self, key, default, low, high):
        """A number of the settings file; someone may have typed something else there."""
        try:
            return max(low, min(high, self._get(key, default, int)))
        except (TypeError, ValueError):
            return default

    def _time(self, key, default):
        value = self._get(key, default)
        return value if TIME.match(value) else default

    @Property(str, notify=changed)
    def haUrl(self):
        """Home Assistant address for the kiosk widgets, e.g. http://homeassistant.local:8123."""
        return self._get("homeAssistant/url", "")

    @haUrl.setter
    def haUrl(self, value):
        self._set("homeAssistant/url", str(value).strip())

    @Property(str, notify=changed)
    def haToken(self):
        """Long-lived access token of Home Assistant; stored in Quartercore.conf (only readable by the user)."""
        return self._get("homeAssistant/token", "")

    @haToken.setter
    def haToken(self, value):
        self._set("homeAssistant/token", str(value).strip())
        try:
            os.chmod(self.store.fileName(), 0o600)
        except OSError:
            pass

    @Property(str, notify=changed)
    def serverUrl(self):
        return self._get("serverUrl", DEFAULT_URL)

    @serverUrl.setter
    def serverUrl(self, value):
        self._set("serverUrl", value.strip().rstrip("/") or DEFAULT_URL)

    # "system" follows the desktop language
    @Property(str, notify=changed)
    def language(self):
        return self._get("language", "system")

    @language.setter
    def language(self, value):
        self._set("language", value)

    @Property(bool, notify=changed)
    def closeToTray(self):
        return self._get("closeToTray", True, bool)

    @closeToTray.setter
    def closeToTray(self, value):
        self._set("closeToTray", bool(value))

    @Property(bool, notify=changed)
    def startMinimized(self):
        """Autostart opens only the tray icon, not the window."""
        return self._get("startMinimized", True, bool)

    @startMinimized.setter
    def startMinimized(self, value):
        self._set("startMinimized", bool(value))
        if self.autostart:
            self._write_autostart()

    @Property(bool, notify=changed)
    def edgeKiosk(self):
        """Shows the native kiosk fullscreen on the XENEON EDGE."""
        return self._get("edgeKiosk", False, bool)

    @edgeKiosk.setter
    def edgeKiosk(self, value):
        self._set("edgeKiosk", bool(value))

    # --- the kiosk (kiosk.py) ---

    @Property(str, notify=changed)
    def kioskScreen(self):
        """"" for the XENEON EDGE, "window", or the name of a screen such as DP-1."""
        return self._get("kiosk/screen", "")

    @kioskScreen.setter
    def kioskScreen(self, value):
        self._set("kiosk/screen", str(value))

    @Property(int, notify=changed)
    def kioskZoom(self):
        return self._number("kiosk/zoom", 100, 50, 300)

    @kioskZoom.setter
    def kioskZoom(self, value):
        self._set("kiosk/zoom", max(50, min(300, int(value))))

    @Property(bool, notify=changed)
    def nightMode(self):
        return self._get("kiosk/night", False, bool)

    @nightMode.setter
    def nightMode(self, value):
        self._set("kiosk/night", bool(value))

    @Property(str, notify=changed)
    def nightFrom(self):
        return self._time("kiosk/nightFrom", "23:00")

    @nightFrom.setter
    def nightFrom(self, value):
        if TIME.match(str(value)):
            self._set("kiosk/nightFrom", str(value))

    @Property(str, notify=changed)
    def nightTo(self):
        return self._time("kiosk/nightTo", "07:00")

    @nightTo.setter
    def nightTo(self, value):
        if TIME.match(str(value)):
            self._set("kiosk/nightTo", str(value))

    @Property(int, notify=changed)
    def nightBrightness(self):
        """In percent; 0 is black."""
        return self._number("kiosk/nightBrightness", 20, 0, 90)

    @nightBrightness.setter
    def nightBrightness(self, value):
        self._set("kiosk/nightBrightness", max(0, min(90, int(value))))

    # --- warnings on the desktop (alerts.py); 0 turns one off ---

    @Property(bool, notify=changed)
    def alerts(self):
        return self._get("alerts/on", False, bool)

    @alerts.setter
    def alerts(self, value):
        self._set("alerts/on", bool(value))

    @Property(int, notify=changed)
    def alertCpu(self):
        return self._number("alerts/cpu", 90, 0, 120)

    @alertCpu.setter
    def alertCpu(self, value):
        self._set("alerts/cpu", int(value))

    @Property(int, notify=changed)
    def alertGpu(self):
        return self._number("alerts/gpu", 85, 0, 120)

    @alertGpu.setter
    def alertGpu(self, value):
        self._set("alerts/gpu", int(value))

    @Property(int, notify=changed)
    def alertDisk(self):
        return self._number("alerts/disk", 95, 0, 100)

    @alertDisk.setter
    def alertDisk(self, value):
        self._set("alerts/disk", int(value))

    @Property(int, notify=changed)
    def alertBattery(self):
        return self._number("alerts/battery", 15, 0, 100)

    @alertBattery.setter
    def alertBattery(self, value):
        self._set("alerts/battery", int(value))

    @Property(bool, notify=changed)
    def checkUpdates(self):
        """Looks on GitHub for new versions of Quartercore and the store widgets."""
        return self._get("checkUpdates", True, bool)

    @checkUpdates.setter
    def checkUpdates(self, value):
        self._set("checkUpdates", bool(value))

    @Property(bool, notify=changed)
    def autostart(self):
        return autostart_file().exists()

    @autostart.setter
    def autostart(self, value):
        if value:
            self._write_autostart()
        else:
            autostart_file().unlink(missing_ok=True)
        self.changed.emit()

    def _write_autostart(self):
        path = autostart_file()
        path.parent.mkdir(parents=True, exist_ok=True)
        args = " --minimized" if self.startMinimized else ""
        path.write_text(
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=Quartercore\n"
            "Comment=Control your Corsair devices on Linux through OpenLinkHub\n"
            "Exec=%s%s\n"
            "Icon=quartercore\n"
            "Terminal=false\n"
            "X-GNOME-Autostart-enabled=true\n" % (launch_command(), args))
