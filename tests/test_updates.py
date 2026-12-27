# Tests for the updates of Quartercore and the store widgets; nothing is fetched or installed for real
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later

import io
import json
import subprocess
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace

from PySide6.QtCore import QCoreApplication, QObject, Signal

from quartercore import updates as u
from quartercore.customwidgets.store import StoreError


def release_zip(version, install="echo ok\n", name="quartercore-x"):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr(name + "/install.sh", install)
        archive.writestr(name + "/quartercore/__init__.py", '__version__ = "%s"\n' % version)
    return data.getvalue()


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.app = Path(tmp.name) / "app"
        self.app.mkdir()
        (self.app / "old.txt").write_text("old")
        self.release = {"version": "1.2.0", "tag": "v1.2.0", "url": "x"}

    def test_newest_release(self):
        def answer(tag):
            return lambda url, limit: json.dumps({"tag_name": tag}).encode()
        self.assertEqual(u.newest_release("0.39.0", answer("v0.40.0"))["version"], "0.40.0")
        self.assertEqual(u.newest_release("0.9.0", answer("v0.10.0"))["version"], "0.10.0")
        for tag in ("v0.39.0", "v0.38.0", "nightly", "v1.0.0/../x"):
            self.assertEqual(u.newest_release("0.39.0", answer(tag)), {}, tag)
        with self.assertRaises(u.UpdateError):
            u.newest_release("0.39.0", lambda url, limit: b"[]")

    def install(self, data, run=subprocess.run):
        u.install_release(self.release, lambda url, limit: data, run, self.app)

    def test_runs_the_installer_of_the_release(self):
        script = "set -e\nrm -rf '%s'\nmkdir '%s'\ncp quartercore/__init__.py '%s/new.txt'\n" % ((self.app,) * 3)
        self.install(release_zip("1.2.0", script))
        self.assertEqual([p.name for p in self.app.iterdir()], ["new.txt"])

    def test_failed_install_puts_the_old_version_back(self):
        with self.assertRaisesRegex(u.UpdateError, "disk full"):
            self.install(release_zip("1.2.0", "rm -rf '%s'\necho disk full >&2\nexit 1\n" % self.app))
        self.assertEqual((self.app / "old.txt").read_text(), "old")

    def test_wrong_downloads_are_not_run(self):
        def run(*_a, **_k):
            self.fail("ran an installer")
        for data in (b"no zip", release_zip("9.9.9")):
            with self.assertRaises(u.UpdateError):
                self.install(data, run)

    def test_restart_waits_for_the_old_process(self):
        command = u.restart_command(42, True, ["--url", "http://x", "--minimized"])
        self.assertEqual(command[4], "42")
        self.assertEqual(command[6:], ["--url", "http://x", "--minimized"])
        child = subprocess.Popen(["sleep", "0.6"])
        out = Path(self.app) / "started"
        command = u.restart_command(child.pid, False)
        started = time.monotonic()
        waiting = subprocess.Popen(command[:5] + ["touch", str(out)])
        child.wait()
        waiting.wait(10)
        self.assertTrue(out.exists())
        self.assertGreater(time.monotonic() - started, 0.5)

    def test_a_checkout_is_not_replaced(self):
        self.assertFalse(u.is_installed(self.app / "quartercore"))
        self.assertTrue(u.is_installed(u.install_dir().resolve() / "quartercore"))


class FakeStore:
    def __init__(self):
        self.found = [{"id": "a", "name": "A", "kind": "catalog", "ref": "a"},
                      {"id": "b", "name": "B", "kind": "community", "ref": "x/b"}]
        self.updated = []

    def updates(self):
        return list(self.found)

    def update(self, widget_id):
        if widget_id == "b":
            raise StoreError("runs code", 409)
        self.updated.append(widget_id)


class FakeWidgets(QObject):
    storeDone = Signal(str, str, str)

    def __init__(self):
        super().__init__()
        self.store = FakeStore()
        self.reloads = 0

    def reload(self):
        self.reloads += 1


class UpdatesTest(unittest.TestCase):
    def setUp(self):
        self.qt = QCoreApplication.instance() or QCoreApplication([])
        self.widgets = FakeWidgets()
        self.installed, self.unsaved, self.events = [], False, []
        self.updates = u.Updates(self.widgets, SimpleNamespace(checkUpdates=True), lambda: self.unsaved, installed=True,
                                 release=lambda: {"version": "1.2.0", "tag": "v1.2.0", "url": "x"},
                                 install=self.installed.append)
        self.updates.restartNeeded.connect(lambda: self.events.append("restart"))
        self.updates.reviewNeeded.connect(lambda: self.events.append("review"))
        self.updates.check()
        self.wait(lambda: not self.updates.checking)

    def wait(self, ready):
        end = time.monotonic() + 5
        while not ready() and time.monotonic() < end:
            self.qt.processEvents()
            time.sleep(0.01)
        self.assertTrue(ready())

    def test_check_finds_both_kinds(self):
        self.assertEqual((self.updates.count, self.updates.app["version"]), (3, "1.2.0"))

    def test_one_button_updates_everything_and_restarts(self):
        self.updates.updateAll()
        self.wait(lambda: not self.updates.busy)
        self.assertEqual(self.widgets.store.updated, ["a"])
        self.assertEqual(self.installed[0]["tag"], "v1.2.0")
        self.assertEqual(self.events, ["restart"])

    def test_one_widget(self):
        self.updates.updateWidget("a")
        self.wait(lambda: not self.updates.busy)
        self.assertEqual(([w["id"] for w in self.updates.widgets], self.installed, self.widgets.reloads), (["b"], [], 1))

    def test_code_goes_to_the_store_first(self):
        self.updates.updateWidget("b")
        self.wait(lambda: not self.updates.busy)
        self.assertEqual((self.events, self.updates.review["ref"], self.updates.count), (["review"], "x/b", 3))

    def test_unsaved_layout_is_not_lost(self):
        self.unsaved = True
        self.updates.updateAll()
        self.assertFalse(self.updates.busy)
        self.assertNotEqual(self.updates.error, "")

    def test_failed_install_does_not_restart(self):
        def fail(_release):
            raise u.UpdateError("no space")
        self.updates._install = fail
        self.updates.updateAll()
        self.wait(lambda: not self.updates.busy)
        self.assertIn("no space", self.updates.error)
        self.assertNotIn("restart", self.events)
        self.assertEqual(self.updates.app["version"], "1.2.0")

    def test_removed_widget_leaves_the_list(self):
        self.widgets.storeDone.emit("uninstall", "a", "")
        self.assertEqual([w["id"] for w in self.updates.widgets], ["b"])


if __name__ == "__main__":
    unittest.main()
