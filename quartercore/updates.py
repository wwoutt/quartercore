# Updates: tells when Quartercore or a widget from the store has a new version, installs it with one click
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Context property "appUpdates" (WidgetLoader.qml has an id "updates"). Two kinds:
# - widgets from the store: compared with the catalog (SHA-256 of the files) or
#   with the newest commit of their repository;
# - Quartercore itself, with all built-in widgets: the newest release of
#   wwoutt/quartercore on GitHub. Its source zip is unpacked and its own
#   install.sh run, then Quartercore starts again.
#
# Looking happens shortly after the start and a few times a day (a setting turns
# it off); nothing is installed before the user presses the button. A widget of
# the community that runs code still has to be read and confirmed in the store.

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from PySide6.QtCore import Property, QObject, Qt, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices

from . import __version__
from .customwidgets.store import StoreError

REPOSITORY = "wwoutt/quartercore"
FIRST_CHECK_MS = 20 * 1000
CHECK_EVERY_MS = 6 * 3600 * 1000
MAX_DOWNLOAD = 50 * 1024 * 1024
MAX_UNPACKED = 200 * 1024 * 1024
TAG = re.compile(r"v?(\d+)\.(\d+)\.(\d+)$")
HERE = Path(__file__).resolve().parent


class UpdateError(Exception):
    pass


def version_key(text):
    """(0, 39, 0) of "v0.39.0"; None for anything else, such as a test release."""
    found = TAG.match(str(text or ""))
    return tuple(int(n) for n in found.groups()) if found else None


def install_dir():
    """Where install.sh puts Quartercore."""
    return Path.home() / ".local/share/quartercore"


def is_installed(package=HERE):
    """True when this copy was put there by install.sh; a checkout is not replaced."""
    return Path(package).parent == install_dir().resolve()


def get(url, limit, timeout=30):
    request = urllib.request.Request(url, headers={"User-Agent": "Quartercore"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = response.read(limit + 1)
    except urllib.error.HTTPError as e:
        raise UpdateError("GitHub answered %d" % e.code)
    if len(data) > limit:
        raise UpdateError("the download is too large")
    return data


def newest_release(current=__version__, fetch=get):
    """{"version", "tag", "url"} of a release newer than current, else {}."""
    api = os.environ.get("QUARTERCORE_GITHUB_API", "https://api.github.com").rstrip("/")
    try:
        release = json.loads(fetch("%s/repos/%s/releases/latest" % (api, REPOSITORY), 1 << 20))
        tag = release["tag_name"]
    except (ValueError, KeyError, TypeError):
        raise UpdateError("unexpected answer of GitHub")
    new = version_key(tag)
    if new is None or new <= (version_key(current) or (0, 0, 0)):
        return {}
    return {"version": "%d.%d.%d" % new, "tag": tag,
            "url": "https://github.com/%s/releases/tag/%s" % (REPOSITORY, tag)}


def unpack(data_file, target, version):
    """Unpacks a source zip; the folder with install.sh, checked to be that version of Quartercore."""
    with zipfile.ZipFile(data_file) as archive:
        if sum(i.file_size for i in archive.infolist()) > MAX_UNPACKED:
            raise UpdateError("the download is too large")
        archive.extractall(target)      # drops absolute paths and ".."
    roots = [p for p in Path(target).iterdir() if p.is_dir()]
    if len(roots) != 1 or not (roots[0] / "install.sh").is_file():
        raise UpdateError("the download is not a Quartercore release")
    try:
        text = (roots[0] / "quartercore/__init__.py").read_text(encoding="utf-8")
    except OSError:
        text = ""
    found = re.search(r'^__version__ = "([^"]+)"', text, re.M)
    if not found or found.group(1) != version:
        raise UpdateError("the download is not Quartercore %s" % version)
    return roots[0]


def install_release(release, fetch=get, run=subprocess.run, app=None):
    """Downloads a release and runs its install.sh; the old version comes back when that fails."""
    app = Path(app or install_dir())
    host = os.environ.get("QUARTERCORE_GITHUB_URL", "https://github.com").rstrip("/")
    with tempfile.TemporaryDirectory(prefix="quartercore-update-") as work:
        work = Path(work)
        archive = work / "release.zip"
        archive.write_bytes(fetch("%s/%s/archive/refs/tags/%s.zip" % (host, REPOSITORY, release["tag"]), MAX_DOWNLOAD))
        try:
            root = unpack(archive, work / "new", release["version"])
        except zipfile.BadZipFile:
            raise UpdateError("the download is damaged")
        backup = work / "old"
        if app.exists():
            shutil.copytree(app, backup, symlinks=True)
        try:
            result = run(["bash", str(root / "install.sh")], cwd=str(root), stdin=subprocess.DEVNULL,
                         capture_output=True, text=True, timeout=300)
            problem = "" if result.returncode == 0 else (result.stderr or result.stdout or "").strip()[-300:] or "failed"
        except (OSError, subprocess.SubprocessError) as e:
            problem = str(e)
        if problem:
            if backup.exists():
                shutil.rmtree(app, ignore_errors=True)
                shutil.copytree(backup, app, symlinks=True, dirs_exist_ok=True)
            raise UpdateError("install.sh: " + problem)


def restart_command(pid, minimized, arguments=()):
    """Starts Quartercore again as soon as process pid is gone."""
    keep = [a for a in arguments if a != "--minimized"] + (["--minimized"] if minimized else [])
    script = 'n=0; while kill -0 "$1" 2>/dev/null && [ $n -lt 150 ]; do sleep 0.2; n=$((n+1)); done; ' \
             'shift; exec "$@"'
    return ["sh", "-c", script, "sh", str(pid), str(Path.home() / ".local/bin/quartercore")] + keep


class Updates(QObject):
    changed = Signal()
    reviewNeeded = Signal()             # a widget update must be read first: show the store
    restartNeeded = Signal()            # the new version is in place
    _finished = Signal(object)          # from a thread to the main thread

    def __init__(self, custom_widgets, settings=None, unsaved=None, parent=None, installed=None,
                 release=newest_release, install=install_release):
        super().__init__(parent)
        self.custom = custom_widgets
        self.settings = settings
        self.unsaved = unsaved or (lambda: False)
        self._can_install = is_installed() if installed is None else installed
        self._release = release
        self._install = install
        self._app = {}
        self._widgets = []
        self._busy = False
        self._checking = False
        self._error = ""
        self._review = {}
        self._finished.connect(self._deliver, Qt.QueuedConnection)
        self.timer = QTimer(self, interval=CHECK_EVERY_MS, timeout=self._timed)
        # Installed or removed in the store: the list may be old
        custom_widgets.storeDone.connect(self._store_done)

    def _deliver(self, work):
        work()

    def start(self):
        self.timer.start()
        QTimer.singleShot(FIRST_CHECK_MS, self._timed)

    def _timed(self):
        if self.settings is None or self.settings.checkUpdates:
            self.check()

    # --- for QML ---

    @Property("QVariantMap", notify=changed)
    def app(self):
        """version, tag and url of a newer Quartercore, or empty."""
        return self._app

    @Property("QVariantList", notify=changed)
    def widgets(self):
        """Store widgets with a newer version: id, name, kind, ref."""
        return self._widgets

    @Property(int, notify=changed)
    def count(self):
        return len(self._widgets) + (1 if self._app else 0)

    @Property(bool, constant=True)
    def canInstall(self):
        return self._can_install

    @Property(bool, notify=changed)
    def busy(self):
        return self._busy

    @Property(bool, notify=changed)
    def checking(self):
        return self._checking

    @Property(str, notify=changed)
    def error(self):
        return self._error

    @Property("QVariantMap", notify=changed)
    def review(self):
        """kind and ref of the widget the store has to show, or empty."""
        return self._review

    @Slot()
    def reviewShown(self):
        self._review = {}
        self.changed.emit()

    # --- looking ---

    @Slot()
    def check(self):
        if self._busy or self._checking:
            return
        self._checking = True
        self.changed.emit()

        def work():
            app, widgets, error = None, None, ""
            try:
                app = self._release()
            except (UpdateError, OSError, ValueError) as e:
                error = str(e)
            try:
                widgets = self.custom.store.updates()
            except (StoreError, OSError, ValueError) as e:
                error = error or str(e)

            def done():
                # What couldn't be looked up keeps its last answer
                self._app = self._app if app is None else app
                self._widgets = self._widgets if widgets is None else widgets
                self._error = error
                self._checking = False
                self.changed.emit()
            self._finished.emit(done)
        threading.Thread(target=work, daemon=True).start()

    def _store_done(self, _what, widget_id, error):
        if error:
            return
        left = [w for w in self._widgets if w["id"] != widget_id]
        if len(left) != len(self._widgets):
            self._widgets = left
            self.changed.emit()

    # --- installing ---

    @Slot(str)
    def updateWidget(self, widget_id):
        self._update([w for w in self._widgets if w["id"] == widget_id], None)

    @Slot()
    def updateAll(self):
        """The one button: all widgets, then Quartercore itself (which starts again)."""
        app = self._app or None
        if app and not self._can_install:
            self.openRelease()
            app = None
        if app and self.unsaved():
            self._error = self.tr("Save or undo the changed layout first, Quartercore restarts for the update")
            self.changed.emit()
            return
        self._update(list(self._widgets), app)

    @Slot()
    def openRelease(self):
        if self._app:
            QDesktopServices.openUrl(QUrl(self._app["url"]))

    def _update(self, widgets, app):
        if self._busy or self._checking or not (widgets or app):
            return
        self._busy, self._error = True, ""
        self.changed.emit()

        def work():
            done_ids, review, errors, restart = [], {}, [], False
            for widget in widgets:
                try:
                    self.custom.store.update(widget["id"])
                    done_ids.append(widget["id"])
                except StoreError as e:
                    if e.code == 409:
                        review = review or {"kind": widget["kind"], "ref": widget["ref"]}
                    else:
                        errors.append("%s: %s" % (widget["name"], e))
                except (OSError, ValueError) as e:
                    errors.append("%s: %s" % (widget["name"], e))
            if app:
                try:
                    self._install(app)
                    restart = True
                except (UpdateError, OSError, ValueError, shutil.Error) as e:
                    errors.append(str(e))

            def done():
                self._busy = False
                self._error = " · ".join(errors)
                self._widgets = [w for w in self._widgets if w["id"] not in done_ids]
                if restart:
                    self._app = {}
                elif review:
                    self._review = review
                self.changed.emit()
                if done_ids:
                    self.custom.reload()
                if restart:
                    self.restartNeeded.emit()
                elif review:
                    self.reviewNeeded.emit()
            self._finished.emit(done)
        threading.Thread(target=work, daemon=True).start()


def restart(minimized):
    """Starts the new version once this process has ended; the caller quits."""
    subprocess.Popen(restart_command(os.getpid(), minimized, sys.argv[1:]), cwd=str(Path.home()),
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)
