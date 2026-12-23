# Tests for the kiosk widgets 49-53 (quartercore/gamewidgets.py)
# Author: wwoutt (2026-12-23), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Run: python3 -m unittest discover -s tests

import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quartercore import gamewidgets as g  # noqa: E402


class LoginsTest(unittest.TestCase):
    def test_events(self):
        lines = [("sudo", "  wwoutt : TTY=pts/1 ; PWD=/home ; USER=root ; COMMAND=/usr/bin/true"),
                 ("sudo", "pam_unix(sudo:session): session opened for user root(uid=0) by wwoutt(uid=1000)"),
                 ("sudo", "pam_unix(sudo:auth): authentication failure; logname=wwoutt uid=1000"),
                 ("sshd", "Failed password for invalid user admin from 10.0.0.9 port 2222 ssh2"),
                 ("sshd", "Accepted publickey for wwoutt from 10.0.0.2 port 5000 ssh2"),
                 ("sddm-helper", "pam_unix(sddm:session): session opened for user wwoutt(uid=1000) by (uid=0)"),
                 ("systemd-logind", "New session 3 of user wwoutt."),
                 ("sudo", "  wwoutt : a password is required ; TTY=pts/1 ; USER=root ; COMMAND=/usr/bin/true")]
        out = "\n".join(json.dumps({"SYSLOG_IDENTIFIER": s, "MESSAGE": m, "__REALTIME_TIMESTAMP": str((i + 1) * 10**6)})
                        for i, (s, m) in enumerate(lines))
        calls = []
        logins = g.Logins(run=lambda args: calls.append(args) or (0, out), which=lambda n: "/usr/bin/" + n)
        view = g.logins_view(logins.read(12), 12)
        self.assertIn("-12h", calls[0])
        self.assertIn("sudo", calls[0])
        self.assertEqual((view["login"], view["sudo"], view["failed"]), (2, 1, 2))
        self.assertEqual(view["latest"][0]["source"], "sddm-helper")      # sudo -n doesn't count
        self.assertIsNone(g.Logins(which=lambda n: None).read())


class KernelTest(unittest.TestCase):
    def test_drivers(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for card, driver, vendor in (("card1", "i915", "0x8086"), ("card2", "nvidia", "0x10de"), ("card3", "", "0x1002")):
                device = root / "drm" / card / "device"
                device.mkdir(parents=True)
                (device / "vendor").write_text(vendor + "\n")
                if driver:
                    (root / "drivers" / driver).mkdir(parents=True)
                    os.symlink(root / "drivers" / driver, device / "driver")
            (root / "drm" / "card2-DP-1").mkdir()
            (root / "module" / "nvidia").mkdir(parents=True)
            (root / "module" / "nvidia" / "version").write_text("620.85.02\n")
            (root / "nvidia").write_text("NVRM version: NVIDIA UNIX Open Kernel Module for x86_64  620.85.02\n")
            cards = g.gpu_drivers(root / "drm", root / "module", root / "nvidia", installed=lambda m: "625.10")
            view = g.kernel_view("7.3.9", cards)
            self.assertEqual([(c["name"], c["driver"], c["version"], c["ok"]) for c in view["gpus"]],
                             [("Intel", "i915", "", True), ("NVIDIA", "nvidia", "620.85.02 (open)", True),
                              ("AMD", "none", "", False)])
            self.assertTrue(view["restart"])
            same = g.gpu_drivers(root / "drm", root / "module", root / "nvidia", installed=lambda m: "620.85.02")
            self.assertFalse(g.kernel_view("7.3.9", same)["restart"])


CSV = ("os,cpu,gpu,ram,kernel,driver,cpuscheduler\nBazzite,i9,RTX,64,7.3,620,\n"
       "fps,frametime,cpu_load,gpu_load,cpu_temp,gpu_temp\n"
       + "".join("%d,%.2f,10,90,50,60\n" % (f, 1000 / f) for f in (60, 120, 120, 30, 120)))


class MangoHudTest(unittest.TestCase):
    def test_parse_and_views(self):
        self.assertEqual(len(g.parse_mangohud(CSV)), 5)
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(g.MangoHud().read(folder), {})
            (Path(folder) / "Game_2026-12-23_19-00-00_summary.csv").write_text("x")
            log = Path(folder) / "Cyberpunk2077_2026-12-23_19-00-00.csv"
            log.write_text(CSV)
            found = g.MangoHud().read(folder)
            self.assertEqual(found["game"], "Cyberpunk2077")
            fps = g.fps_view(found)
            self.assertEqual((fps["fps"], fps["average"], fps["low"], fps["history"]), ("120", "90", "30", [0.5, 1, 1, 0.25, 1]))
            frames = g.frametime_view(found)
            self.assertEqual((frames["frametime"], frames["worst"], frames["spikes"]), ("8.3 ms", "33.3 ms", 1))
            old = time.time() - 60
            os.utime(log, (old, old))
            self.assertFalse(g.fps_view(g.MangoHud().read(folder))["playing"])
        self.assertEqual(g.fps_view(g.MangoHud().read("/nope"))["reason"], "noLog")
        self.assertIsNone(g.MangoHud().read(None))

    def test_config(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertIsNone(g.mangohud_folder(folder))
            (Path(folder) / "MangoHud").mkdir()
            (Path(folder) / "MangoHud" / "MangoHud.conf").write_text("fps\n# output_folder=/x\noutput_folder = ~/logs\n")
            self.assertEqual(g.mangohud_folder(folder), os.path.expanduser("~/logs"))


class SteamTest(unittest.TestCase):
    def test_playing_and_last(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "Steam"
            (root / "steamapps").mkdir(parents=True)
            (root / "userdata" / "42" / "config").mkdir(parents=True)
            (root / "userdata" / "42" / "config" / "localconfig.vdf").write_text(
                '"UserLocalConfigStore"\n{\n "Software" { "Valve" { "Steam" { "apps" {\n'
                ' "730" { "LastPlayed" "1700000000" "Playtime" "611" }\n'
                ' "218" { "LastPlayed" "1718296055" "Playtime" "202331" "PlaytimeDisconnected" "1" }\n'
                '} } } }\n}\n')
            library = Path(folder) / "Games"
            (library / "steamapps").mkdir(parents=True)
            (root / "steamapps" / "libraryfolders.vdf").write_text('"libraryfolders" { "0" { "path" "%s" } }' % library)
            (library / "steamapps" / "appmanifest_730.acf").write_text('"AppState" { "appid" "730" "name" "Counter-Strike 2" }')
            proc = Path(folder) / "proc"
            (proc / "100").mkdir(parents=True)
            (proc / "100" / "cmdline").write_bytes(b"bash\0")
            clock = [1000.0]
            steam = g.Steam(root, str(proc), clock=lambda: clock[0])
            last = g.steam_view(steam.read())
            self.assertEqual((last["playing"], last["name"], last["total"]), (False, "App 218", "3372 h"))
            (proc / "200").mkdir()
            (proc / "200" / "cmdline").write_bytes(b"/home/u/.steam/ubuntu12_32/reaper\0SteamLaunch\0AppId=730\0--\0game")
            steam.read()
            clock[0] += 125
            now = g.steam_view(steam.read())
            self.assertEqual((now["playing"], now["name"], now["session"], now["total"]),
                             (True, "Counter-Strike 2", "2 min", "10.2 h"))
        self.assertIsNone(g.Steam(root=None).read() if g.steam_root(("/nope",)) else None)
        self.assertFalse(g.steam_view(None)["available"])


if __name__ == "__main__":
    unittest.main()
