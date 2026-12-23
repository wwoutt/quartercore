# Tests for the kiosk widgets 44-48 (quartercore/hostwidgets.py)
# Author: wwoutt (2026-12-23), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Run: python3 -m unittest discover -s tests

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quartercore import hostwidgets as h  # noqa: E402


def which(*present):
    return lambda name: "/usr/bin/" + name if name in present else None


class UpdatesTest(unittest.TestCase):
    def test_rpm_ostree_and_flatpak(self):
        answers = {"rpm-ostree": (77, "No updates available.\n"),
                   "flatpak": (0, "com.example.One\ncom.example.Two\n")}
        updates = h.Updates(run=lambda args: answers[args[0]], which=which("rpm-ostree", "flatpak", "dnf"),
                            ostree=lambda: True)
        view = h.updates_view(updates.read())
        self.assertEqual([(r["name"], r["count"]) for r in view["rows"]], [("rpm-ostree", 0), ("Flatpak", 2)])
        self.assertEqual((view["pending"], view["failed"]), (2, False))
        answers["rpm-ostree"] = (0, "AvailableUpdate:\n  Version: 43\n")
        self.assertEqual(h.updates_view(updates.read())["rows"][0], {"name": "rpm-ostree", "count": 1, "image": True})

    def test_dnf_apt_pacman(self):
        dnf = h.Updates(run=lambda args: (100, "\nkernel.x86_64  6.18  updates\nbash.x86_64  5.3  updates\n"
                                                "Obsoleting Packages\n"),
                        which=which("dnf"), ostree=lambda: False)
        self.assertEqual(dnf.read(), {"system": ("dnf", 2), "flatpak": None})
        apt = h.Updates(run=lambda args: (0, "Listing...\nbash/stable 5.2 amd64 [upgradable from: 5.1]\n"),
                        which=which("apt"), ostree=lambda: False)
        self.assertEqual(apt.read()["system"], ("apt", 1))
        pacman = h.Updates(run=lambda args: (2, ""), which=which("checkupdates"), ostree=lambda: False)
        self.assertEqual(pacman.read()["system"], ("pacman", 0))
        failed = h.Updates(run=lambda args: (1, ""), which=which("dnf"), ostree=lambda: False)
        self.assertTrue(h.updates_view(failed.read())["failed"])
        self.assertIsNone(h.Updates(which=which(), ostree=lambda: False).read())
        self.assertFalse(h.updates_view(None)["available"])


class ContainersTest(unittest.TestCase):
    def test_podman(self):
        out = json.dumps([{"Names": ["web"], "Image": "docker.io/library/nginx:latest", "State": "exited",
                           "Status": "Exited (1) 2 hours ago"},
                          {"Names": ["box"], "Image": "registry/fedora-toolbox:43", "State": "running",
                           "Status": "Up 3 hours"},
                          {"Names": ["done"], "Image": "alpine", "State": "exited", "Status": "Exited (0) 1 day ago"}])
        view = h.containers_view(h.Containers(run=lambda args, timeout=0: (0, out), which=which("podman")).read())
        self.assertEqual([(c["name"], c["level"], c["image"]) for c in view["containers"]],
                         [("box", "ok", "fedora-toolbox:43"), ("done", "off", "alpine"), ("web", "fail", "nginx:latest")])
        self.assertEqual((view["running"], view["count"], view["tool"]), (1, 3, "podman"))

    def test_docker_and_none(self):
        out = '{"Names":"db","Image":"postgres","State":"running","Status":"Up 1 hour"}\n'
        found = h.Containers(run=lambda args, timeout=0: (0, out), which=which("docker")).read()
        self.assertEqual(found["containers"][0]["name"], "db")
        self.assertIsNone(h.Containers(which=which()).read())
        self.assertIsNone(h.Containers(run=lambda args, timeout=0: (125, ""), which=which("podman")).read())


class HwmonTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)

    def tearDown(self):
        self.folder.cleanup()

    def chip(self, number, name, values):
        folder = self.root / ("hwmon%d" % number)
        folder.mkdir()
        (folder / "name").write_text(name + "\n")
        for item, value in values.items():
            if item.endswith("_label"):
                (folder / item).write_text(value + "\n")
            else:
                (folder / (item + "_input")).write_text("%d\n" % value)

    def test_board_and_voltages(self):
        self.chip(0, "coretemp", {"temp1": 50000, "temp1_label": "Package id 0"})
        self.chip(1, "gigabyte_wmi", {"temp1": 31000, "temp2": 0, "temp3": 75000})
        self.chip(2, "nct6798", {"temp1": 40000, "temp1_label": "SYSTIN", "in0": 1104, "in0_label": "Vcore", "in1": 12096})
        self.chip(3, "spd5118", {"temp1": 36500})
        self.chip(4, "corsairpsu", {"in0": 230000, "in0_label": "v_in", "temp1": 40000})
        rows = h.board_temperatures(self.root)
        self.assertEqual(rows, [("Board 1", 31.0), ("Board 2", 75.0), ("SYSTIN", 40.0), ("RAM 1", 36.5)])
        view = h.board_view(rows, {"warnAt": 70})
        self.assertEqual([(s["name"], s["value"], s["warn"]) for s in view["sensors"]][1], ("Board 2", "75", True))
        self.assertEqual(h.voltages_view(h.voltages(self.root))["voltages"],
                         [{"chip": "nct6798", "name": "Vcore", "value": "1.104 V"},
                          {"chip": "nct6798", "name": "in1", "value": "12.10 V"},
                          {"chip": "PSU", "name": "v_in", "value": "230.00 V"}])

    def test_nothing(self):
        self.assertIsNone(h.board_temperatures(self.root / "none"))
        self.assertEqual(h.board_view(None, {})["reason"], "noHwmon")
        self.chip(0, "coretemp", {"temp1": 50000})
        self.assertEqual(h.board_view(h.board_temperatures(self.root), {})["reason"], "noSensors")
        self.assertEqual(h.voltages_view(h.voltages(self.root))["reason"], "noSensors")


class JournalTest(unittest.TestCase):
    def test_errors(self):
        lines = [{"SYSLOG_IDENTIFIER": "kernel", "MESSAGE": "usb 1-2: device descriptor read/64, error -71",
                  "__REALTIME_TIMESTAMP": "2000000000"},
                 {"_COMM": "pipewire", "MESSAGE": [104, 105], "__REALTIME_TIMESTAMP": "3000000000"},
                 {"SYSLOG_IDENTIFIER": "kernel", "MESSAGE": "x  \n y", "__REALTIME_TIMESTAMP": "1000000000"}]
        out = "\n".join(json.dumps(l) for l in lines) + "\nnot json\n"
        calls = []
        journal = h.JournalErrors(run=lambda args, timeout=0: calls.append(args) or (0, out), which=which("journalctl"))
        view = h.journal_view(journal.read(2), 2)
        self.assertIn("-2h", calls[0])
        self.assertEqual((view["count"], view["hours"]), (3, 2))
        self.assertEqual(view["sources"], [{"name": "kernel", "count": 2}, {"name": "pipewire", "count": 1}])
        self.assertEqual([e["message"] for e in view["latest"]],
                         ["hi", "usb 1-2: device descriptor read/64, error -71", "x y"])
        self.assertIsNone(h.JournalErrors(which=which()).read())
        self.assertFalse(h.journal_view(None)["available"])


if __name__ == "__main__":
    unittest.main()
