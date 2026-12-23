# Tests for the kiosk widgets 54-58 (quartercore/playwidgets.py)
# Author: wwoutt (2026-12-23), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Run: python3 -m unittest discover -s tests

import io
import json
import os
import signal
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PySide6.QtCore import QCoreApplication  # noqa: E402

from quartercore import playwidgets as p  # noqa: E402
from test_backend import wait  # noqa: E402

app = QCoreApplication.instance() or QCoreApplication(sys.argv)


def steam_folder(folder):
    root = Path(folder) / "Steam"
    (root / "steamapps").mkdir(parents=True)
    (root / "userdata" / "42" / "config").mkdir(parents=True)
    (root / "userdata" / "42" / "config" / "localconfig.vdf").write_text(
        '"apps" { "730" { "LastPlayed" "1700000000" } "570" { "LastPlayed" "1710000000" } }')
    for app, name in ((730, "Counter-Strike 2"), (570, "Dota 2"), (1493710, "Proton Experimental"), (440, "Team Fortress 2")):
        (root / "steamapps" / ("appmanifest_%d.acf" % app)).write_text('"AppState" { "appid" "%d" "name" "%s" }' % (app, name))
    return root


class LauncherTest(unittest.TestCase):
    def test_games(self):
        with tempfile.TemporaryDirectory() as folder:
            root = steam_folder(folder)
            view = p.launcher_view(root, 3)
            self.assertEqual([g["name"] for g in view["games"]], ["Dota 2", "Counter-Strike 2", "Team Fortress 2"])
            self.assertEqual(p.own_steam_id(root), str(76561197960265728 + 42))
            self.assertEqual(p.launch_url(570).toString(), "steam://rungameid/570")
        self.assertEqual(p.launcher_view(None)["reason"], "noSteam")


class FriendsTest(unittest.TestCase):
    def test_online(self):
        urls = []

        def fetch(url):
            urls.append(url)
            if "GetFriendList" in url:
                return {"friendslist": {"friends": [{"steamid": "1"}, {"steamid": "2"}, {"steamid": "3"}]}}
            return {"response": {"players": [
                {"personaname": "Zoe", "personastate": 1},
                {"personaname": "Bob", "personastate": 3},
                {"personaname": "Ann", "personastate": 1, "gameextrainfo": "Dota 2"},
                {"personaname": "Off", "personastate": 0}]}}
        view = p.friends_view(p.SteamFriends(fetch).read("KEY", "765"))
        self.assertEqual([(f["name"], f["state"], f["game"]) for f in view["friends"]],
                         [("Ann", "online", "Dota 2"), ("Zoe", "online", ""), ("Bob", "away", "")])
        self.assertIn("steamids=1%2C2%2C3", urls[1])

    def test_errors(self):
        def refuse(code):
            def fetch(url):
                raise urllib.error.HTTPError(url, code, "x", {}, io.BytesIO())
            return fetch
        self.assertEqual(p.friends_view(p.SteamFriends(refuse(401)).read("K", "1"))["reason"], "private")
        self.assertEqual(p.friends_view(p.SteamFriends(refuse(403)).read("K", "1"))["reason"], "badKey")
        self.assertEqual(p.friends_view(p.SteamFriends().read("", "1"))["reason"], "noKey")
        self.assertEqual(p.friends_view(p.SteamFriends().read("K", ""))["reason"], "noId")


class PowerProfileTest(unittest.TestCase):
    def test_read_and_set(self):
        state = {"active": "balanced"}
        calls = []

        def call(*args):
            calls.append(args)
            if args[1] == "net.hadess.PowerProfiles":
                return None
            if args[0] == "set-property":
                state["active"] = args[-1]
                return {}
            if args[-1] == "ActiveProfile":
                return {"type": "s", "data": state["active"]}
            return {"type": "aa{sv}", "data": [{"Profile": {"type": "s", "data": n}} for n in
                                               ("performance", "power-saver", "balanced")]}
        profiles = p.PowerProfiles(call, which=lambda n: "/usr/bin/busctl")
        view = p.profile_view(profiles.read())
        self.assertEqual((view["active"], view["profiles"]), ("balanced", ["power-saver", "balanced", "performance"]))
        self.assertTrue(profiles.set("performance"))
        self.assertFalse(profiles.set("turbo"))
        self.assertEqual(profiles.read()["active"], "performance")
        self.assertIsNone(p.PowerProfiles(lambda *a: None, which=lambda n: "/usr/bin/busctl").read())
        self.assertFalse(p.profile_view(None)["available"])


class GameModeTest(unittest.TestCase):
    def test_view(self):
        view = p.game_mode_view(True, True, {"active": "balanced"}, {"fanProfile": "Performance"})
        self.assertEqual((view["on"], view["parts"]), (True, ["dnd", "power", "fans"]))
        self.assertFalse(p.game_mode_view(False, False, None, {})["available"])


class ScreenRecorderTest(unittest.TestCase):
    def test_replay_signal(self):
        with tempfile.TemporaryDirectory() as folder:
            for pid, comm in (("10", "gpu-screen-reco"), ("11", "bash"), ("12", "gpu-screen-reco")):
                (Path(folder) / pid).mkdir()
                (Path(folder) / pid / "comm").write_text(comm + "\n")
            pids = sorted(p.screen_recorder_pids(folder))
            self.assertEqual(pids, [10, 12])
        sent = []
        self.assertTrue(p.save_screen_recorder_replay(pids, kill=lambda pid, sig: sent.append((pid, sig))))
        self.assertEqual(sent, [(10, signal.SIGUSR1), (12, signal.SIGUSR1)])
        self.assertFalse(p.save_screen_recorder_replay([]))
        self.assertEqual(p.recorder_view(False, "", False, False, True)["tool"], "gsr")
        self.assertEqual(p.recorder_view(False, "password", False, False, False)["reason"], "password")


class ObsTest(unittest.TestCase):
    """A small obs-websocket 5 server: checks the password and answers the requests."""

    def test_auth_and_buttons(self):
        from PySide6.QtWebSockets import QWebSocketServer
        from PySide6.QtNetwork import QHostAddress
        server = QWebSocketServer("obs", QWebSocketServer.SslMode.NonSecureMode)
        self.assertTrue(server.listen(QHostAddress.SpecialAddress.LocalHost, 0))
        got, clients = [], []
        state = {"recording": False}

        def connected():
            client = server.nextPendingConnection()
            clients.append(client)

            def message(text):
                m = json.loads(text)
                got.append(m)
                if m["op"] == 1:
                    if m["d"].get("authentication") != p.obs_auth("secret", "salt", "chal"):
                        client.close()
                        return
                    client.sendTextMessage(json.dumps({"op": 2, "d": {"negotiatedRpcVersion": 1}}))
                elif m["op"] == 6:
                    kind = m["d"]["requestType"]
                    if kind == "ToggleRecord":
                        state["recording"] = not state["recording"]
                        client.sendTextMessage(json.dumps({"op": 5, "d": {
                            "eventType": "RecordStateChanged", "eventData": {"outputActive": state["recording"]}}}))
                    data = {"outputActive": kind == "GetReplayBufferStatus" or state["recording"]}
                    client.sendTextMessage(json.dumps({"op": 7, "d": {"requestType": kind, "responseData": data}}))
            client.textMessageReceived.connect(message)
            client.sendTextMessage(json.dumps({"op": 0, "d": {"rpcVersion": 1, "authentication": {
                "challenge": "chal", "salt": "salt"}}}))
        server.newConnection.connect(connected)
        url = "ws://127.0.0.1:%d" % server.serverPort()

        obs = p.Obs()
        obs.connect_to(url, "")
        self.assertTrue(wait(lambda: obs.error == "password"))
        obs.connect_to(url, "secret")
        self.assertTrue(wait(lambda: obs.ready and obs.replay))
        self.assertFalse(obs.recording)
        obs.request("ToggleRecord")
        self.assertTrue(wait(lambda: obs.recording))
        obs.close()
        server.close()

    @classmethod
    def setUpClass(cls):
        try:
            import PySide6.QtWebSockets  # noqa: F401
        except ImportError:
            raise unittest.SkipTest("Qt WebSockets is not installed")


if __name__ == "__main__":
    unittest.main()
