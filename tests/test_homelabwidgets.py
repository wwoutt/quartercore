# Tests for homelabwidgets.py: external IP, ping monitor, TrueNAS, cameras and doorbell with fakes
# Author: wwoutt (2026-12-24), written by Claude (Anthropic)
# License: GPL-3.0 or later

import json
import socket
import struct
import sys
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quartercore import homelabwidgets as h  # noqa: E402


class ExternalTest(unittest.TestCase):
    def test_ipinfo_and_fallback(self):
        def get(url, timeout=10):
            return json.dumps({"ip": "81.82.83.84", "org": "AS6848 Telenet BV", "city": "Gent",
                               "country": "BE"}).encode(), "application/json"
        found = h.fetch_external(get)
        self.assertEqual((found["provider"], found["asn"]), ("Telenet BV", "AS6848"))

        def fallback(url, timeout=10):
            if "ipinfo" in url:
                raise OSError("rate limited")
            return b"2a02:1810::1\n", "text/plain"
        self.assertEqual(h.fetch_external(fallback)["ip"], "2a02:1810::1")
        view = h.external_view(found, {"hideIp": True})
        self.assertEqual((view["hidden"], view["masked"]), (True, "81.•••.•••.•••"))
        self.assertEqual(h.external_view({"error": True}, {})["reason"], "offline")
        self.assertEqual(h.mask("2a02:1810:4d00::1"), "2a02:1810:…")


class PingTest(unittest.TestCase):
    def test_targets(self):
        self.assertEqual(h.parse_targets("NAS=192.168.1.10 | Site=example.org:443 | 1.1.1.1 | Bad=-x | v6=::1"),
                         [{"name": "NAS", "host": "192.168.1.10", "port": 0},
                          {"name": "Site", "host": "example.org", "port": 443},
                          {"name": "1.1.1.1", "host": "1.1.1.1", "port": 0},
                          {"name": "v6", "host": "::1", "port": 0}])

    def test_monitor(self):
        answers = {"a": 10.0, "b": None}
        monitor = h.PingMonitor(icmp=lambda host: answers[host], tcp=lambda host, port: 5.0, which=lambda n: "/bin/ping")
        targets = h.parse_targets("A=a | B=b | C=c:80")
        for _ in range(3):
            history = monitor.read(targets)
        view = h.pings_view(targets, history)
        a, b, c = view["targets"]
        self.assertEqual((a["ms"], a["uptime"], a["history"]), (10.0, 100, [1.0, 1.0, 1.0]))
        self.assertEqual((b["online"], b["uptime"], b["history"]), (False, 0, [-1, -1, -1]))
        self.assertEqual(c["ms"], 5.0)
        self.assertEqual(view["down"], 1)
        self.assertTrue(h.pings_view(targets, {})["targets"][0]["waiting"])
        self.assertEqual(h.pings_view([], {})["reason"], "noTargets")


class FakeSocket:
    """Answers JSON-RPC calls like TrueNAS does."""

    def __init__(self, url, verify=True):
        self.url, self.verify, self.sent, self.answers = url, verify, [], []

    def send(self, text):
        call = json.loads(text)
        self.sent.append(call["method"])
        result = {"auth.login_with_api_key": call["params"] == ["good"],
                  "pool.query": [{"name": "tank", "status": "ONLINE", "healthy": True, "size": 1000, "allocated": 850,
                                  "free": 150}],
                  "alert.list": [{"formatted": "<b>Pool</b> is degraded", "level": "CRITICAL"},
                                 {"formatted": "old", "level": "WARNING", "dismissed": True}],
                  "system.info": {"hostname": "nas", "version": "25.10.8"}}[call["method"]]
        self.answers += [json.dumps({"jsonrpc": "2.0", "method": "collection_update"}),
                         json.dumps({"jsonrpc": "2.0", "id": call["id"], "result": result})]

    def recv(self):
        return self.answers.pop(0)

    def close(self):
        pass


class TrueNasTest(unittest.TestCase):
    def test_read(self):
        found = h.TrueNas(websocket=FakeSocket).read("nas.local", "good")
        self.assertEqual(found["pools"][0]["fraction"], 0.85)
        self.assertEqual(found["alerts"], [{"text": "Pool is degraded", "level": 3}])
        view = h.truenas_view({"url": "nas.local", "apiKey": "good"}, found)
        self.assertEqual((view["worst"], view["alertCount"], view["version"]), (3, 1, "25.10.8"))
        with self.assertRaises(PermissionError):
            h.TrueNas(websocket=FakeSocket).read("nas.local", "bad")
        self.assertEqual(h.truenas_error(PermissionError()), "key")
        self.assertEqual(h.truenas_error(OSError()), "offline")

    def test_urls_and_states(self):
        self.assertEqual(h.nas_url("nas.local"), "wss://nas.local/api/current")
        self.assertEqual(h.nas_url("https://10.0.0.2:8443/"), "wss://10.0.0.2:8443/api/current")
        self.assertEqual(h.nas_url("http://nas.local"), "")                  # never send a key without TLS
        self.assertEqual(h.truenas_view({"url": "http://nas", "apiKey": "k"}, None)["reason"], "notHttps")
        self.assertEqual(h.truenas_view({}, None)["reason"], "notSet")
        self.assertEqual(h.truenas_view({"url": "nas", "apiKey": "k"}, {"error": "certificate"})["reason"],
                         "certificate")

    def test_websocket_frames(self):
        server, client = socket.socketpair()

        def serve():
            request = b""
            while b"\r\n\r\n" not in request:
                request += server.recv(4096)
            server.sendall(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\n\r\n")
            first, second = server.recv(2)
            length = second & 0x7F
            if length == 126:
                length = struct.unpack("!H", server.recv(2))[0]
            key = server.recv(4)
            data = b""
            while len(data) < length:
                data += server.recv(length - len(data))
            text = bytes(b ^ key[i % 4] for i, b in enumerate(data))
            server.sendall(bytes([0x89, 0]))                                  # a ping first
            reply = b"echo:" + text
            server.sendall(bytes([0x81, 126]) + struct.pack("!H", len(reply)) + reply)
        thread = threading.Thread(target=serve, daemon=True)
        thread.start()
        ws = h.WebSocket("ws://nas/api/current", connect=lambda address, timeout: client)
        ws.send("x" * 300)
        self.assertEqual(ws.recv(), "echo:" + "x" * 300)
        thread.join(2)
        server.close()
        client.close()


class CameraTest(unittest.TestCase):
    def test_read_cameras(self):
        store = h.Snapshots()

        def get(url, headers=None, timeout=10):
            if url.endswith("/api/config"):
                return json.dumps({"cameras": {"front_door": {}, "off": {"enabled": False}, "bad name": {}}}).encode(), ""
            if "camera_proxy" in url:
                self.assertEqual(headers, {"Authorization": "Bearer t"})
                return b"jpeg-ha", "image/jpeg"
            return b"jpeg-frigate", "image/jpeg"
        settings = {"frigateUrl": "nas:5000", "cameraEntities": "camera.garden, light.x"}
        found = h.read_cameras("w", settings, ("http://ha:8123", "t", {"camera.garden": "Garden"}), store, get)
        self.assertEqual([c["name"] for c in found["cameras"]], ["front door", "Garden"])
        self.assertEqual(store.get("w/front_door"), b"jpeg-frigate")
        self.assertEqual(store.get("w/camera.garden"), b"jpeg-ha")
        self.assertEqual(h.cameras_view(settings, found)["cameras"][0]["id"], "w/front_door")
        self.assertEqual(h.cameras_view({}, None)["reason"], "notSet")
        no_ha = h.read_cameras("w", {"cameraEntities": "camera.garden"}, None, store, get)
        self.assertEqual((no_ha["cameras"], no_ha["errors"]), ([], 1))
        self.assertEqual(h.frigate_base("ftp://x"), "")

    def test_doorbell(self):
        now = [1000.0]
        bell = h.Doorbell(clock=lambda: now[0])
        self.assertFalse(bell.update({"entity_id": "binary_sensor.bell", "state": "on", "last_changed": "t0"}))
        self.assertFalse(bell.update({"entity_id": "binary_sensor.bell", "state": "off", "last_changed": "t1"}))
        self.assertTrue(bell.update({"entity_id": "binary_sensor.bell", "state": "on", "last_changed": "t2"}))
        self.assertFalse(bell.update({"entity_id": "binary_sensor.bell", "state": "on", "last_changed": "t2"}))
        self.assertEqual(bell.rang_at, 1000.0)
        event = h.Doorbell()
        self.assertFalse(event.update({"entity_id": "event.bell", "state": "2026-12-24T08:00:00"}))
        self.assertTrue(event.update({"entity_id": "event.bell", "state": "2026-12-24T09:00:00"}))
        settings = {"doorbellEntity": "binary_sensor.bell", "cameraEntity": "camera.door", "showSeconds": 60}
        self.assertTrue(h.doorbell_view(settings, True, 1000, "w/bell", now=1030)["ringing"])
        self.assertFalse(h.doorbell_view(settings, True, 1000, "w/bell", now=1100)["ringing"])
        self.assertEqual(h.doorbell_view(settings, False, 0, "")["reason"], "noHomeAssistant")
        self.assertEqual(h.doorbell_view({}, True, 0, "")["reason"], "notSet")


if __name__ == "__main__":
    unittest.main()
