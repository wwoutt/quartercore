# Tests for netwidgets.py: microphone level, speed test, neighbours, connection and VPN with fakes
# Author: wwoutt (2026-12-24), written by Claude (Anthropic)
# License: GPL-3.0 or later

import io
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quartercore import netwidgets as n  # noqa: E402


class FakeRun:
    def __init__(self, answers):
        self.answers, self.calls = answers, []

    def __call__(self, args, timeout=5):
        self.calls.append(args)
        text = " ".join(args)
        for key, answer in self.answers.items():
            if key in text:
                return answer
        return None


class MicTest(unittest.TestCase):
    def test_level(self):
        self.assertEqual(n.level([]), {"rms": 0.0, "peak": 0.0})
        loud = n.level([32767, -32768] * 100)
        self.assertEqual((loud["rms"], loud["peak"]), (1.0, 1.0))
        quiet = n.level([33] * 100)                       # about -60 dB
        self.assertLess(quiet["rms"], 0.05)
        self.assertEqual(n.mic_command(lambda name: name == "parec")[1], "--device=@DEFAULT_SOURCE@")
        self.assertIsNone(n.mic_command(lambda name: None))

    def test_view(self):
        self.assertEqual(n.mic_view(False, None)["reason"], "noCapture")
        self.assertEqual(n.mic_view(True, {"inputs": []})["reason"], "noMicrophone")
        view = n.mic_view(True, {"inputs": [{"name": "mic", "description": "Mic", "default": True, "mute": True,
                                             "volume": 70}]})
        self.assertEqual((view["name"], view["mute"], view["device"]), ("Mic", True, "mic"))
        self.assertTrue(n.mic_view(True, None)["available"])        # audio not read yet


class SpeedTestTest(unittest.TestCase):
    def test_run_with_fake_network(self):
        now = [0.0]

        def clock():
            return now[0]

        class Response(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        class Opener:
            asked = []

            def open(self, request, timeout=0):
                self.asked.append((request.full_url, len(request.data or b"")))
                now[0] += 0.02 if "bytes=0" in request.full_url else 1.0
                size = int(request.full_url.split("bytes=")[1]) if "bytes=" in request.full_url else 0
                return Response(b"x" * size)
        with tempfile.TemporaryDirectory() as folder:
            test = n.SpeedTest(opener=Opener(), clock=clock, seconds=3, path=Path(folder) / "s.json")
            self.assertEqual(test.view()["phase"], "idle")
            test._run()
            view = test.view()
            self.assertEqual(view["phase"], "done")
            self.assertEqual(view["latency"], 20.0)
            self.assertGreater(view["download"], 0)
            self.assertGreater(view["upload"], 0)
            self.assertTrue(all(u.startswith(n.SPEED_HOST) for u, _ in Opener.asked))
            again = n.SpeedTest(opener=Opener(), path=Path(folder) / "s.json")       # the last result stays
            self.assertEqual(again.view()["download"], view["download"])

    def test_error(self):
        class Opener:
            def open(self, request, timeout=0):
                raise OSError("no network")
        with tempfile.TemporaryDirectory() as folder:
            test = n.SpeedTest(opener=Opener(), path=Path(folder) / "s.json")
            test._run()
            self.assertEqual(test.view()["phase"], "error")
            self.assertIn("no network", test.view()["error"])


class NeighboursTest(unittest.TestCase):
    TABLE = json.dumps([
        {"dst": "192.168.1.10", "dev": "eth0", "lladdr": "AA:BB:CC:00:00:01", "state": ["REACHABLE"]},
        {"dst": "192.168.1.2", "dev": "eth0", "lladdr": "aa:bb:cc:00:00:02", "state": ["STALE"]},
        {"dst": "192.168.1.3", "dev": "eth0", "state": ["FAILED"]},
        {"dst": "fe80::1", "dev": "eth0", "lladdr": "aa:bb:cc:00:00:03", "state": ["REACHABLE"]}])

    def test_read_and_view(self):
        looked = []
        neighbours = n.Neighbours(run=FakeRun({"neigh": self.TABLE}), which=lambda name: "/usr/bin/ip",
                                  resolve=lambda ip: looked.append(ip) or ("router" if ip.endswith(".2") else ""))
        rows = neighbours.read()
        neighbours.read()
        self.assertEqual(sorted(looked), ["192.168.1.10", "192.168.1.2"])       # looked up once each
        view = n.neighbours_view(rows, {"names": "NAS=aa:bb:cc:00:00:01"})
        self.assertEqual([(d["name"], d["online"], d["known"]) for d in view["devices"]],
                         [("NAS", True, True), ("router", False, False)])
        self.assertEqual((view["online"], view["count"]), (1, 2))
        self.assertEqual(len(n.neighbours_view(rows, {"onlineOnly": True})["devices"]), 1)
        self.assertEqual(n.neighbours_view(None, {}), {"available": False})
        self.assertIsNone(n.parse_neigh("not json"))


class ConnectionTest(unittest.TestCase):
    ADDR = json.dumps([{"ifname": "wlan0", "addr_info": [{"family": "inet", "scope": "global", "local": "10.0.0.5"}]},
                       {"ifname": "eth0", "addr_info": [{"family": "inet", "scope": "global", "local": "10.0.0.6"}]}])

    def test_nmcli(self):
        run = FakeRun({"addr": self.ADDR,
                       "device status": "wlan0:wifi:connected:Home\\:Net\neth0:ethernet:connected:Wired\nlo:loopback:connected (externally):lo\n",
                       "wifi list": "no:Other:40:54 Mbit/s:WPA2:1:2412 MHz:wlan0\nyes:Home\\:Net:82:866 Mbit/s:WPA3:44:5220 MHz:wlan0\n"})
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "eth0").mkdir()
            (Path(folder) / "eth0" / "speed").write_text("2500\n")
            found = n.Connection(run=run, which=lambda name: "/usr/bin/" + name, sys_net=folder).read()
        view = n.connection_view(found)
        self.assertEqual((view["wifi"]["ssid"], view["wifi"]["band"], view["wifi"]["bars"], view["wifi"]["ip"]),
                         ("Home:Net", "5 GHz", 4, "10.0.0.5"))
        self.assertEqual((view["wired"][0]["speed"], view["wired"][0]["ip"]), (2500, "10.0.0.6"))

    def test_sysfs_fallback_and_offline(self):
        with tempfile.TemporaryDirectory() as folder:
            for name, state in (("wlp1", "up"), ("lo", "up"), ("eth1", "down")):
                (Path(folder) / name).mkdir()
                (Path(folder) / name / "operstate").write_text(state)
            proc = Path(folder) / "wireless"
            proc.write_text("Inter-| sta-|   Quality\n face | tus | link level\n  wlp1: 0000   49.  -61.  -256\n")
            found = n.Connection(run=FakeRun({}), which=lambda name: None, sys_net=folder, proc=proc).read()
        self.assertEqual(n.connection_view(found)["wifi"]["signal"], 70)
        self.assertEqual(n.connection_view({"wifi": None, "wired": []})["reason"], "offline")
        self.assertEqual(n.connection_view(None)["reason"], "unknown")


class VpnTest(unittest.TestCase):
    STATUS = json.dumps({"BackendState": "Running", "Self": {"HostName": "pc", "TailscaleIPs": ["100.64.0.1"]},
                         "CurrentTailnet": {"Name": "home"},
                         "Peer": {"a": {"HostName": "nas", "Online": True, "ExitNode": True},
                                  "b": {"HostName": "phone", "Online": False}}})

    def test_read_and_toggle(self):
        run = FakeRun({"tailscale status": self.STATUS,
                       "connection show": "Work:0d6c3b0e-1111-2222-3333-444455556666:vpn:no\n"
                                          "Wired:aaaaaaaa-1111-2222-3333-444455556666:802-3-ethernet:yes\n"
                                          "wg0:bbbbbbbb-1111-2222-3333-444455556666:wireguard:yes\n",
                       "connection up": "", "connection down": ""})
        vpn = n.Vpn(run=run, which=lambda name: "/usr/bin/" + name)
        view = n.vpn_view(vpn.read())
        self.assertEqual((view["tailscale"]["online"], view["tailscale"]["peers"], view["tailscale"]["exitNode"]),
                         (1, 2, "nas"))
        self.assertEqual([c["name"] for c in view["connections"]], ["Work", "wg0"])
        self.assertTrue(view["secure"])
        self.assertTrue(vpn.toggle("0d6c3b0e-1111-2222-3333-444455556666", False))
        self.assertEqual(run.calls[-1], ["nmcli", "connection", "up", "uuid", "0d6c3b0e-1111-2222-3333-444455556666"])
        self.assertFalse(vpn.toggle("x; reboot", True))

    def test_not_running(self):
        vpn = n.Vpn(run=FakeRun({}), which=lambda name: "/usr/bin/tailscale" if name == "tailscale" else None)
        view = n.vpn_view(vpn.read())
        self.assertEqual(view["tailscale"]["state"], "NotRunning")
        self.assertFalse(view["secure"])
        self.assertEqual(n.vpn_view(n.Vpn(run=FakeRun({}), which=lambda name: None).read()), {"available": False})


if __name__ == "__main__":
    unittest.main()
