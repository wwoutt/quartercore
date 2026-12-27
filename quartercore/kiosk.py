# The kiosk itself: which screen, how big, night mode and pages that switch by themselves
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Without a choice the kiosk goes to the XENEON EDGE (2560 x 720). It can also
# go to any other screen or be a normal window.

import time
from datetime import datetime

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from . import edgelayout as store
from .edge import find_edge_screen
from .gamewidgets import running_app

WINDOW = "window"
AWAKE_SECONDS = 60


def pick_screen(choice, screens):
    """The screen for the kiosk; None when it isn't there (or the kiosk is a window)."""
    if choice == WINDOW:
        return None
    if not choice:
        return find_edge_screen(screens)
    return next((s for s in screens if s.name() == choice), None)


def between(start, end, now):
    """Whether now ("HH:MM") is from start up to end, also over midnight."""
    if start == end:
        return False
    return start <= now < end if start < end else now >= start or now < end


def wanted_page(pages, now, gaming):
    """The page that should show by itself: a game goes before a time. None when none does."""
    for when, active in (("game", lambda p: gaming), ("time", lambda p: between(p["from"], p["to"], now))):
        for index, page in enumerate(pages):
            if page.get("when") == when and active(page):
                return index
    return None


def screen_label(screen):
    parts = [screen.name(), "%d × %d" % (screen.size().width(), screen.size().height()), screen.model().strip()]
    return " · ".join(p for p in parts if p)


class Kiosk(QObject):
    changed = Signal()

    def __init__(self, settings, edge, app, parent=None, now=None, gaming=None, clock=time.monotonic):
        super().__init__(parent)
        self.settings, self.edge, self.app = settings, edge, app
        self._now = now or (lambda: datetime.now().strftime("%H:%M"))
        self._gaming = gaming or (lambda: bool(running_app()))
        self._clock = clock
        self._awake_until = 0.0
        self._night = False
        self._wanted = None         # the page a rule asked for, so swiping away from it is respected
        self._before = 0
        self._shown = False
        self.timer = QTimer(self, interval=5000, timeout=self.check)
        settings.changed.connect(self.check)
        settings.changed.connect(self.changed)
        app.screenAdded.connect(lambda _s: self.changed.emit())
        app.screenRemoved.connect(lambda _s: self.changed.emit())

    # --- the screen ---

    @Property("QVariantList", notify=changed)
    def screens(self):
        """The choices for the settings; a chosen screen that is gone stays in the list."""
        out = [{"value": "", "name": self.tr("XENEON EDGE (automatic)")}] + [
            {"value": s.name(), "name": screen_label(s)} for s in self.app.screens()] + [
            {"value": WINDOW, "name": self.tr("In a window")}]
        choice = self.settings.kioskScreen
        if choice not in [s["value"] for s in out]:
            out.append({"value": choice, "name": self.tr("%1 (not connected)").replace("%1", choice)})
        return out

    def screen(self):
        return pick_screen(self.settings.kioskScreen, self.app.screens())

    @Property(bool, notify=changed)
    def windowed(self):
        return self.settings.kioskScreen == WINDOW

    @Property(bool, notify=changed)
    def onEdge(self):
        """On the XENEON EDGE itself, where Escape doesn't close the kiosk."""
        screen = self.screen()
        return screen is not None and find_edge_screen([screen]) is not None

    @Property(str, notify=changed)
    def status(self):
        if self.windowed:
            return self.tr("The kiosk is a window.")
        screen = self.screen()
        if screen is not None:
            return self.tr("Screen: %1.").replace("%1", screen_label(screen))
        return self.tr("The chosen screen isn't connected.") if self.settings.kioskScreen \
            else self.tr("No 2560 × 720 screen found. Choose another screen or a window.")

    @Property(float, notify=changed)
    def screenWidth(self):
        """The room for widgets on the chosen screen, with the zoom; 0 without a screen."""
        screen = self.screen()
        return screen.size().width() * 100 / self.settings.kioskZoom if screen else 0.0

    @Property(float, notify=changed)
    def screenHeight(self):
        screen = self.screen()
        return screen.size().height() * 100 / self.settings.kioskZoom if screen else 0.0

    @Property("QVariantMap", notify=changed)
    def fittingGrid(self):
        """The grid for the chosen screen, empty for a window (there the layout is scaled)."""
        if self.screen() is None:
            return {}
        columns, rows = store.grid_for(self.screenWidth, self.screenHeight)
        return {"columns": columns, "rows": rows}

    # --- night ---

    @Property(float, notify=changed)
    def shade(self):
        """How dark the kiosk is: 0 normal, 1 black."""
        if not self._night or self._clock() < self._awake_until:
            return 0.0
        return 1 - self.settings.nightBrightness / 100

    @Slot()
    def wake(self):
        """A touch at night: full brightness for a minute."""
        self._awake_until = self._clock() + AWAKE_SECONDS
        QTimer.singleShot(AWAKE_SECONDS * 1000 + 50, self.changed.emit)
        self.changed.emit()

    # --- running ---

    @Slot(bool)
    def setShown(self, shown):
        self._shown = bool(shown)
        if shown:
            self.timer.start()
            self.check()
        else:
            self.timer.stop()

    @Slot()
    def close(self):
        """Escape or the close button (not on the XENEON EDGE): turns the kiosk off."""
        self.settings.edgeKiosk = False

    @Slot()
    def check(self):
        s, now = self.settings, self._now()
        night = s.nightMode and between(s.nightFrom, s.nightTo, now)
        if night != self._night:
            self._night = night
            self._awake_until = 0.0
            self.changed.emit()
        if self._shown:
            self._switch_page(now)

    def _switch_page(self, now):
        pages = self.edge.pages
        # Looking for a game reads the list of programs, so only when a page asks for it
        gaming = any(p.get("when") == "game" for p in pages) and self._gaming()
        wanted = wanted_page(pages, now, gaming)
        if wanted == self._wanted:
            return
        if wanted is None:
            # Back to where the user was, unless they went elsewhere meanwhile
            if self.edge.page == self._wanted:
                self.edge.showPage(self._before)
        else:
            if self._wanted is None:
                self._before = self.edge.page
            self.edge.showPage(wanted)
        self._wanted = wanted
