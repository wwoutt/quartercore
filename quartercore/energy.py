# Energy meter: adds up the power the power supply draws from the wall, per day
# Author: wwoutt (2026-12-23), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Stored in ~/.config/Quartercore/energy.json as {"days": {"2026-12-23": kWh}}, so the
# totals survive a restart. Only measured while Quartercore polls the power supply.

import json
import os
import time
from datetime import date, timedelta
from pathlib import Path

KEEP_DAYS = 400
SAVE_EVERY = 60          # seconds between writes to disk
MAX_GAP = 10             # a longer pause between samples is not counted (sleep, no data)


def energy_path():
    home = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return home / "Quartercore" / "energy.json"


def totals(days, today):
    """kWh of today, this week (from Monday) and this month."""
    def since(first):
        return sum(kwh for day, kwh in days.items() if first.isoformat() <= day <= today.isoformat())
    return {"today": days.get(today.isoformat(), 0.0),
            "week": since(today - timedelta(days=today.weekday())),
            "month": since(today.replace(day=1))}


class EnergyMeter:
    def __init__(self, path=None, clock=time.monotonic):
        self.path = Path(path) if path else energy_path()
        self.clock = clock
        self.days = {}
        self._last = None
        self._saved = clock()
        try:
            data = json.loads(self.path.read_text())
            self.days = {k: float(v) for k, v in (data.get("days") or {}).items()}
        except (OSError, ValueError, TypeError, AttributeError):
            self.days = {}

    def add(self, watts, today=None):
        """Counts the power since the previous sample."""
        now = self.clock()
        last, self._last = self._last, now
        if last is None or watts is None or watts <= 0 or not 0 < now - last <= MAX_GAP:
            return
        day = (today or date.today()).isoformat()
        self.days[day] = self.days.get(day, 0.0) + watts * (now - last) / 3_600_000
        if now - self._saved >= SAVE_EVERY:
            self.save()

    def save(self):
        self._saved = self.clock()
        for old in sorted(self.days)[:-KEEP_DAYS]:
            del self.days[old]
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(".tmp")
            temporary.write_text(json.dumps({"days": self.days}, indent=1))
            temporary.replace(self.path)
        except OSError:
            pass

    def totals(self, today=None):
        return totals(self.days, today or date.today())
