# Warnings on the desktop: hot CPU or GPU, a full disk, an empty battery
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Off until the user turns them on. A warning comes once, and again only after
# the value was fine in between. A temperature must be too high twice in a row
# (15 seconds apart), so a short peak says nothing.

from PySide6.QtCore import QObject, QTimer

from . import sensors
from .batteries import other_batteries
from .deskwidgets import desktop_notify

INTERVAL_MS = 15000
IN_A_ROW = 2
MARGIN = 5              # this far back before the same warning can come again


class Watcher:
    """Decides when a value is worth a warning."""

    def __init__(self):
        self.high = {}          # key -> times in a row
        self.warned = set()

    def update(self, key, value, limit, times=1, below=False):
        """True when this value needs a warning now. below: warn when it is low instead of high."""
        if value is None:
            return False
        if below:
            value, limit = -value, -limit
        if value < limit:
            self.high.pop(key, None)
            if value < limit - MARGIN:
                self.warned.discard(key)
            return False
        self.high[key] = self.high.get(key, 0) + 1
        if self.high[key] < times or key in self.warned:
            return False
        self.warned.add(key)
        return True


def full_disks(rows):
    """{device: (mount point, percent)}: file systems on one device (btrfs) count once, by their shortest path."""
    out = {}
    for row in sorted(rows, key=lambda r: len(r["MountPoint"])):
        if row.get("AvailableData"):
            out.setdefault(row["Device"], (row["MountPoint"], row["UsedPercent"]))
    return out


class Alerts(QObject):
    def __init__(self, settings, backend, local, parent=None, notify=desktop_notify, disks=sensors.storage_usage,
                 batteries=lambda: other_batteries()[0]):
        super().__init__(parent)
        self.settings, self.backend, self.local = settings, backend, local
        self.notify, self.disks, self.batteries = notify, disks, batteries
        self.watcher = Watcher()
        self.timer = QTimer(self, interval=INTERVAL_MS, timeout=self.check)
        settings.changed.connect(self._setting)
        self._setting()

    def _setting(self):
        if self.settings.alerts and not self.timer.isActive():
            self.timer.start()
        elif not self.settings.alerts and self.timer.isActive():
            self.timer.stop()
            self.watcher = Watcher()

    def check(self):
        s = self.settings
        for key, name, value, limit in (("cpu", self.tr("The CPU is hot"), self.local.cpu, s.alertCpu),
                                        ("gpu", self.tr("The GPU is hot"), self.local.gpu, s.alertGpu)):
            if limit and self.watcher.update(key, value, limit, IN_A_ROW):
                self.notify(name, "%.0f °C" % value)
        if s.alertDisk:
            for device, (mount, percent) in full_disks(self.disks()).items():
                if self.watcher.update("disk:" + device, percent, s.alertDisk):
                    self.notify(self.tr("Disk almost full"), "%s: %.0f %%" % (mount, percent))
        if s.alertBattery:
            self._battery_rows(self.batteries())
            if self.backend.connected:
                self.backend.api.get("/api/systray", self._systray)

    def _systray(self, ok, data, error):
        if ok and self.settings.alerts and self.settings.alertBattery:
            self._battery_rows((((data or {}).get("data") or {}).get("battery")) or {})

    def _battery_rows(self, found):
        for serial, battery in found.items():
            try:
                level = int(battery.get("Level"))
            except (TypeError, ValueError):
                continue
            # A device that is off says 0
            if level <= 0 or battery.get("Charging"):
                continue
            if self.watcher.update("battery:" + serial, level, self.settings.alertBattery, below=True):
                self.notify(self.tr("Battery almost empty"), "%s: %d %%" % (battery.get("Device") or serial, level))
