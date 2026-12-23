# Tests for the kiosk widgets 39-43 (quartercore/systemwidgets.py)
# Author: wwoutt (2026-12-23), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Run: python3 -m unittest discover -s tests

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quartercore import systemwidgets as s  # noqa: E402


class Clock:
    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now


class CpuPowerTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)
        for zone, name in (("intel-rapl:0", "package-0"), ("intel-rapl:0:0", "core")):
            (self.root / zone).mkdir()
            (self.root / zone / "name").write_text(name + "\n")
            (self.root / zone / "max_energy_range_uj").write_text("1000000000\n")

    def tearDown(self):
        self.folder.cleanup()

    def energy(self, zone, uj):
        (self.root / zone / "energy_uj").write_text("%d\n" % uj)

    def test_watts_and_wrap(self):
        clock = Clock()
        power = s.CpuPower(self.root, clock)
        self.energy("intel-rapl:0", 999_000_000)
        self.energy("intel-rapl:0:0", 10_000_000)
        self.assertEqual(power.read(), {})
        clock.now += 2
        self.energy("intel-rapl:0", 99_000_000)          # wrapped: +100 J in 2 s
        self.energy("intel-rapl:0:0", 70_000_000)        # +60 J
        reading = power.read()
        self.assertEqual(reading["total"], 50.0)          # only the package counts in the total
        self.assertEqual(s.cpu_power_view(reading, [25.0, 50.0])["history"], [0.5, 1.0])
        view = s.cpu_power_view(reading, [50.0])
        self.assertEqual((view["watts"], view["parts"]), ("50 W", [{"name": "Cores", "watts": "30.0 W"}]))

    def test_no_access_and_no_rapl(self):
        self.energy("intel-rapl:0", 1)
        self.energy("intel-rapl:0:0", 1)
        (self.root / "intel-rapl:0" / "energy_uj").chmod(0)
        (self.root / "intel-rapl:0:0" / "energy_uj").chmod(0)
        import os
        if os.geteuid() != 0:
            self.assertEqual(s.CpuPower(self.root).read(), "noAccess")
            self.assertEqual(s.cpu_power_view("noAccess", [])["reason"], "noAccess")
        self.assertIsNone(s.CpuPower(self.root / "none").read())
        self.assertEqual(s.cpu_power_view(None, [])["reason"], "noRapl")


DRIVES = {
    "/org/freedesktop/UDisks2/drives/NVME": {
        ("org.freedesktop.UDisks2.Drive", "Model"): "WD SN850X",
        ("org.freedesktop.UDisks2.NVMe.Controller", "SmartPowerOnHours"): 11075,
        ("org.freedesktop.UDisks2.NVMe.Controller", "SmartTemperature"): 322,
        ("org.freedesktop.UDisks2.NVMe.Controller", "SmartCriticalWarning"): [],
    },
    "/org/freedesktop/UDisks2/drives/SATA": {
        ("org.freedesktop.UDisks2.Drive", "Model"): "Patriot P210",
        ("org.freedesktop.UDisks2.Drive.Ata", "SmartSupported"): True,
        ("org.freedesktop.UDisks2.Drive.Ata", "SmartPowerOnSeconds"): 36252000,
        ("org.freedesktop.UDisks2.Drive.Ata", "SmartTemperature"): 302,
        ("org.freedesktop.UDisks2.Drive.Ata", "SmartFailing"): False,
        ("org.freedesktop.UDisks2.Drive.Ata", "SmartNumBadSectors"): 505,
    },
}


def fake_busctl(*args):
    """busctl --json=short answers, as {"type", "data"} values."""
    if args[0] == "get-property":
        value = DRIVES.get(args[2], {}).get((args[3], args[4]))
        return None if value is None else {"type": "v", "data": value}
    if args[0] == "call":
        return [{"percent_used": {"type": "y", "data": 1}, "avail_spare": {"type": "y", "data": 100},
                 "spare_thresh": {"type": "y", "data": 10}, "media_errors": {"type": "t", "data": 0}}]
    return None


class DiskHealthTest(unittest.TestCase):
    def test_drives(self):
        udisks = s.UDisks(call=fake_busctl, tree=lambda: "/org/freedesktop/UDisks2\n" + "\n".join(DRIVES),
                          which=lambda name: "/usr/bin/busctl")
        view = s.disk_health_view(udisks.read())
        self.assertEqual(view["problems"], 1)
        first, second = view["drives"]
        self.assertEqual((first["model"], first["level"], first["reason"], first["count"]),
                         ("Patriot P210", "warn", "badSectors", 505))
        self.assertEqual((first["hours"], first["temperature"]), (10070, "29 °C"))
        self.assertEqual((second["model"], second["level"], second["worn"], second["temperature"]),
                         ("WD SN850X", "ok", 1, "49 °C"))

    def test_status_order(self):
        self.assertEqual(s.drive_status({"failing": True})[0], "fail")
        self.assertEqual(s.drive_status({"warnings": ["spare"]})[1], "criticalWarning")
        self.assertEqual(s.drive_status({"spare": 5, "spareLimit": 10})[1], "noSpare")
        self.assertEqual(s.drive_status({"used": 95})[:2], ("warn", "wornOut"))
        self.assertEqual(s.drive_status({"used": 10})[0], "ok")

    def test_without_udisks(self):
        self.assertIsNone(s.UDisks(which=lambda name: None).read())
        self.assertFalse(s.disk_health_view(None)["available"])


class DiskActivityTest(unittest.TestCase):
    def test_rates(self):
        with tempfile.TemporaryDirectory() as folder:
            block = Path(folder) / "block"
            for name in ("nvme0n1", "loop0", "zram0"):
                (block / name).mkdir(parents=True)
            stats = Path(folder) / "diskstats"
            line = " 259 0 %s 1 0 %d 0 1 0 %d 0 0 0 0\n"
            stats.write_text(line % ("nvme0n1", 0, 0) + line % ("nvme0n1p1", 0, 0) + line % ("loop0", 0, 0))
            clock = Clock()
            activity = s.DiskActivity(str(stats), str(block), clock)
            self.assertEqual(activity.read(), {})
            clock.now += 2
            stats.write_text(line % ("nvme0n1", 4096, 2048) + line % ("nvme0n1p1", 4096, 0) + line % ("loop0", 99, 0))
            rates = activity.read()
            self.assertEqual(rates, {"nvme0n1": (4096 * 512 / 2, 2048 * 512 / 2)})
            view = s.disk_activity_view(rates, {"nvme0n1": "WD SN850X"})
            self.assertEqual((view["read"], view["write"], view["disks"][0]["name"]), ("1.0 MB/s", "512 KB/s", "WD SN850X"))
            self.assertEqual(view["disks"][0]["readFill"], 1.0)
        self.assertIsNone(s.DiskActivity("/nope").read())

    def test_models(self):
        with tempfile.TemporaryDirectory() as folder:
            block, udev = Path(folder) / "block", Path(folder) / "udev"
            for name, number, model in (("sda", "8:0", "Patriot P210 102"), ("nvme0n1", "259:0", "WD SN850X")):
                (block / name / "device").mkdir(parents=True)
                (block / name / "dev").write_text(number + "\n")
                (block / name / "device" / "model").write_text(model + "\n")
            udev.mkdir()
            (udev / "b8:0").write_text("S:disk/by-id/x\nE:ID_MODEL=Patriot_P210_1024GB\n")
            self.assertEqual(s.disk_models(str(block), str(udev)),
                             {"sda": "Patriot P210 1024GB", "nvme0n1": "WD SN850X"})


class SwapTest(unittest.TestCase):
    def test_zram(self):
        with tempfile.TemporaryDirectory() as folder:
            swaps = Path(folder) / "swaps"
            swaps.write_text("Filename Type Size Used Priority\n/dev/zram0 partition 16777212 4194303 100\n")
            (Path(folder) / "zram0").mkdir()
            (Path(folder) / "zram0" / "mm_stat").write_text("4000000000 1000000000 1048576000 0 0 0 0 0 0\n")
            view = s.swap_view(s.swap_info(str(swaps), folder))
            self.assertTrue(view["hasSwap"] and view["zram"])
            self.assertAlmostEqual(view["percent"], 25.0, places=2)
            self.assertEqual((view["used"], view["size"], view["ratio"]), ("4.0 GB", "16.0 GB", "3.8×"))
            swaps.write_text("Filename Type Size Used Priority\n")
            self.assertFalse(s.swap_view(s.swap_info(str(swaps), folder))["hasSwap"])
        self.assertFalse(s.swap_view(s.swap_info("/nope"))["available"])


class ServicesTest(unittest.TestCase):
    def test_states(self):
        self.assertEqual(s.parse_units("OpenLinkHub, quartercore-core  foo.timer"),
                         ["OpenLinkHub.service", "quartercore-core.service", "foo.timer"])
        answers = {("--system", "OpenLinkHub.service"): "LoadState=loaded\nActiveState=active\nSubState=running\n",
                   ("--system", "quartercore-core.service"): "LoadState=not-found\nActiveState=inactive\nSubState=dead\n",
                   ("--user", "quartercore-core.service"): "LoadState=loaded\nActiveState=failed\nSubState=failed\n",
                   ("--system", "gone.service"): "LoadState=not-found\nActiveState=inactive\nSubState=dead\n",
                   ("--user", "gone.service"): "LoadState=not-found\nActiveState=inactive\nSubState=dead\n"}
        services = s.Services(run=lambda args: answers[(args[1], args[-1])], which=lambda name: "/usr/bin/systemctl")
        view = s.services_view(services.read(["OpenLinkHub.service", "quartercore-core.service", "gone.service"]))
        self.assertEqual([(r["name"], r["level"], r["user"], r["state"]) for r in view["services"]],
                         [("OpenLinkHub", "ok", False, "running"), ("quartercore-core", "fail", True, "failed"),
                          ("gone", "off", False, "missing")])
        self.assertEqual(view["down"], 2)
        self.assertEqual(s.services_view([])["reason"], "noServices")
        self.assertEqual(s.services_view(None)["reason"], "noSystemd")


if __name__ == "__main__":
    unittest.main()
