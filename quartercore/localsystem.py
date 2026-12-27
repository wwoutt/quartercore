# System values read by Quartercore itself: the overview without OpenLinkHub, and the warnings
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Gives the same values as OpenLinkHub's API (see Backend.refresh), so the
# overview and the tray don't care where they come from.

from PySide6.QtCore import QObject, QTimer, Signal

from . import sensors as own_sensors

INTERVAL_MS = 3000
QUIET_EVERY = 5         # with no window to show them in: once in 15 seconds


class LocalSystem(QObject):
    changed = Signal()

    def __init__(self, parent=None, sensors=own_sensors, visible=lambda: False, wanted=lambda: False):
        """visible: a window shows the values. wanted: the tray or the warnings need them now and then."""
        super().__init__(parent)
        self.sensors, self.visible, self.wanted = sensors, visible, wanted
        self.values = {}
        self.cpu = self.gpu = None      # °C
        self._load = sensors.CpuLoad()
        self._gpu = sensors.GpuReader(self)
        self._gpu.updated.connect(self._gpu_done)
        self._ticks = 0
        self.timer = QTimer(self, interval=INTERVAL_MS, timeout=self.tick)

    def start(self):
        self.timer.start()
        self.tick()

    def tick(self):
        ticks, self._ticks = self._ticks, self._ticks + 1
        if self.visible() or (self.wanted() and ticks % QUIET_EVERY == 0):
            self.read()

    def read(self):
        self.cpu = self.sensors.cpu_temperature()
        values = {"cpuTemp": temperature(self.cpu), "memory": self.sensors.memory_usage(),
                  "storage": self.sensors.storage_temperatures()}
        load = self._load.read()
        if load is not None:
            values["cpuLoad"] = load
        self.values = dict(self.values, **values)
        self._gpu.refresh()
        self.changed.emit()

    def _gpu_done(self):
        self.gpu = self._gpu.temperature
        self.values = dict(self.values, gpuTemp=temperature(self.gpu))
        if self._gpu.load is None:
            self.values.pop("gpuLoad", None)
        else:
            self.values["gpuLoad"] = self._gpu.load
        self.changed.emit()


def temperature(value):
    return "" if value is None else "%.1f °C" % value
