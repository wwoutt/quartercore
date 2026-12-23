# Tests for the kiosk widgets 59-63 (quartercore/onlinewidgets.py)
# Author: wwoutt (2026-12-23), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Run: python3 -m unittest discover -s tests
# Nothing here goes online: Discord is a fake socket, the web APIs are fake fetchers.

import datetime
import io
import json
import os
import socket
import stat
import struct
import sys
import tempfile
import threading
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quartercore import onlinewidgets as o  # noqa: E402


class PingTest(unittest.TestCase):
    def test_icmp_and_tcp(self):
        answers = iter([20.0, None, 30.0, 25.0])
        ping = o.Ping(icmp=lambda host: next(answers), tcp=lambda host, port: 7.5, which=lambda n: "/usr/bin/ping")
        for _ in range(4):
            found = ping.read("game.example")
        view = o.ping_view(found)
        self.assertEqual((view["ms"], view["average"], view["lost"], view["jitter"]), ("25", "25", 25, "7.5"))
        self.assertEqual(view["values"], [20 / 30, 0, 1.0, 25 / 30])
        view = o.ping_view(ping.read("game.example", 27015))   # another target: a new history
        self.assertEqual((view["host"], view["ms"], len(view["values"])), ("game.example:27015", "8", 1))
        self.assertEqual(o.ping_view(ping.read(" "))["reason"], "noHost")
        self.assertEqual(o.ping_view(o.Ping(which=lambda n: None).read("x"))["reason"], "noPing")

    def test_parse_ping_output(self):
        class Result:
            stdout = "64 bytes from 1.1.1.1: icmp_seq=1 ttl=58 time=18.4 ms\n"
        self.assertEqual(o._ping_icmp("1.1.1.1", run=lambda *a, **k: Result()), 18.4)


class FakeDiscord(threading.Thread):
    """A Discord app on a Unix socket that speaks the RPC framing."""

    def __init__(self, path, accept_token="good"):
        super().__init__(daemon=True)
        self.server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.server.bind(str(path))
        self.server.listen(4)
        self.accept_token = accept_token
        self.voice = {"mute": False, "deaf": False}
        self.commands = []

    def run(self):
        while True:
            try:
                conn, _ = self.server.accept()
            except OSError:
                return
            threading.Thread(target=self.serve, args=(conn,), daemon=True).start()

    def serve(self, conn):
        def send(op, data):
            body = json.dumps(data).encode()
            conn.sendall(struct.pack("<II", op, len(body)) + body)

        def receive():
            head = conn.recv(8)
            if len(head) < 8:
                return None, None
            op, length = struct.unpack("<II", head)
            body = b""
            while len(body) < length:
                body += conn.recv(length - len(body))
            return op, json.loads(body)
        with conn:
            op, hello = receive()
            if hello is None or hello.get("client_id") != "123":
                send(2, {"code": 4000, "message": "Invalid Client ID"})
                return
            send(1, {"cmd": "DISPATCH", "evt": "READY", "data": {"v": 1}})
            while True:
                op, message = receive()
                if message is None:
                    return
                cmd, args, nonce = message["cmd"], message["args"], message["nonce"]
                self.commands.append(cmd)
                send(1, {"cmd": "DISPATCH", "evt": "VOICE_STATE_UPDATE", "data": {}})    # an event in between
                if cmd == "AUTHORIZE":
                    data = {"code": "the-code"}
                elif cmd == "AUTHENTICATE":
                    if args["access_token"] != self.accept_token:
                        send(1, {"cmd": cmd, "evt": "ERROR", "nonce": nonce, "data": {"message": "Invalid token"}})
                        continue
                    data = {"user": {"username": "me"}}
                elif cmd == "GET_SELECTED_VOICE_CHANNEL":
                    data = {"name": "Raid", "voice_states": [
                        {"nick": "Ann", "voice_state": {"self_mute": True}},
                        {"user": {"username": "bob"}, "voice_state": {}}]}
                elif cmd == "GET_VOICE_SETTINGS":
                    data = dict(self.voice)
                elif cmd == "SET_VOICE_SETTINGS":
                    self.voice.update(args)
                    data = dict(self.voice)
                send(1, {"cmd": cmd, "nonce": nonce, "data": data})


class DiscordTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name) / "discord-ipc-0"
        self.fake = FakeDiscord(self.path)
        self.fake.start()
        self.posts = []

    def tearDown(self):
        self.fake.server.close()
        self.folder.cleanup()

    def discord(self, token="good"):
        def post(url, form):
            self.posts.append(form)
            return {"access_token": token, "refresh_token": "r", "expires_in": 604800}
        return o.Discord(sockets=lambda: [self.path], post=post, token_file=Path(self.folder.name) / "token.json")

    def test_voice_and_mute(self):
        discord = self.discord()
        view = o.discord_view(discord.read("123", "secret"))
        self.assertEqual((view["channel"], view["mute"]), ("Raid", False))
        self.assertEqual(view["people"], [{"name": "Ann", "muted": True, "deaf": False},
                                          {"name": "bob", "muted": False, "deaf": False}])
        self.assertEqual(self.posts[0]["grant_type"], "authorization_code")
        token_file = Path(self.folder.name) / "token.json"
        self.assertEqual(stat.S_IMODE(os.stat(token_file).st_mode), 0o600)
        self.assertTrue(discord.set_voice("123", "secret", mute=True, deaf=False))
        self.assertTrue(discord.read("123", "secret")["mute"])
        discord.close()
        # A new start uses the kept token: no second "allow" window
        self.fake.commands.clear()
        again = self.discord()
        self.assertEqual(again.read("123", "secret")["channel"], "Raid")
        self.assertNotIn("AUTHORIZE", self.fake.commands)
        again.close()

    def test_errors(self):
        self.assertEqual(self.discord().read("", "")["error"], "noClient")
        self.assertEqual(self.discord().read("999", "secret")["error"], "badClient")
        refused = self.discord(token="bad")
        self.assertEqual(refused.read("123", "secret")["error"], "denied")
        self.assertFalse((Path(self.folder.name) / "token.json").exists())
        nothing = o.Discord(sockets=lambda: [], token_file=Path(self.folder.name) / "t.json")
        self.assertEqual(o.discord_view(nothing.read("123", "s"))["reason"], "notRunning")

    def test_socket_places(self):
        runtime = Path(self.folder.name) / "run"
        (runtime / "app" / "com.discordapp.Discord").mkdir(parents=True)
        (runtime / "app" / "com.discordapp.Discord" / "discord-ipc-0").touch()
        self.assertEqual(o.discord_sockets(runtime), [runtime / "app" / "com.discordapp.Discord" / "discord-ipc-0"])


def http_error(code, body=b"{}"):
    return urllib.error.HTTPError("https://x", code, "x", {}, io.BytesIO(body))


class TwitchTest(unittest.TestCase):
    def test_live(self):
        calls = []

        def fetch(url, headers=None, data=None):
            calls.append((url, headers))
            if "oauth2" in url:
                return {"access_token": "app", "expires_in": 5000}
            return {"data": [{"user_login": "small", "user_name": "Small", "viewer_count": 3, "game_name": "Chess"},
                             {"user_login": "big", "user_name": "Big", "viewer_count": 900, "title": "hi"}]}
        twitch = o.Twitch(fetch)
        view = o.twitch_view(twitch.read("cid", "sec", "Big, small bad-name!"))
        self.assertEqual([s["login"] for s in view["live"]], ["big", "small"])
        self.assertEqual(view["channels"], 2)
        self.assertIn("user_login=big&user_login=small", calls[1][0])
        self.assertEqual(calls[1][1], {"Client-Id": "cid", "Authorization": "Bearer app"})
        twitch.read("cid", "sec", "big")
        self.assertEqual(sum(1 for url, _ in calls if "oauth2" in url), 1)     # token reused

    def test_errors(self):
        def refuse(url, headers=None, data=None):
            raise http_error(403)
        self.assertEqual(o.Twitch(refuse).read("c", "s", "a")["error"], "badClient")
        self.assertEqual(o.Twitch().read("", "", "a")["error"], "noClient")
        self.assertEqual(o.Twitch().read("c", "s", " ")["error"], "noChannels")


class AchievementsTest(unittest.TestCase):
    def test_progress(self):
        def fetch(url):
            self.assertIn("appid=570", url)
            return {"playerstats": {"gameName": "Dota 2", "achievements": [
                {"apiname": "a", "name": "First", "achieved": 1, "unlocktime": 100},
                {"apiname": "b", "name": "Second", "achieved": 1, "unlocktime": 200},
                {"apiname": "c", "name": "Third", "achieved": 0, "unlocktime": 0},
                {"apiname": "d", "name": "Fourth", "achieved": 0, "unlocktime": 0}]}}
        view = o.achievements_view(o.Achievements(fetch).read("K", "765", 570))
        self.assertEqual((view["name"], view["done"], view["total"], view["fraction"]), ("Dota 2", 2, 4, 0.5))
        self.assertEqual([a["name"] for a in view["recent"]], ["Second", "First"])

    def test_errors(self):
        def private(url):
            raise http_error(403, b'{"playerstats": {"error": "Profile is not public", "success": false}}')

        def no_stats(url):
            raise http_error(400, b'{"playerstats": {"error": "Requested app has no stats", "success": false}}')
        self.assertEqual(o.Achievements(private).read("K", "1", 5)["error"], "private")
        self.assertEqual(o.Achievements(no_stats).read("K", "1", 5, "Game")["error"], "noStats")
        self.assertEqual(o.Achievements().read("K", "1", None)["error"], "noGame")
        self.assertEqual(o.Achievements().read("", "1", 5)["error"], "noKey")


class ReleaseTest(unittest.TestCase):
    def test_countdown(self):
        today = datetime.date(2026, 12, 23)
        view = o.countdown_view({"gameName": "Game", "releaseDate": "2027-01-02"}, None, today)
        self.assertEqual((view["name"], view["days"], view["date"], view["out"]), ("Game", 10, "02-01-2027", False))
        store = o.SteamRelease(lambda url: {"42": {"success": True, "data": {
            "name": "Big Game", "release_date": {"coming_soon": True, "date": "12 Mar, 2027"}}}}).read(42)
        view = o.countdown_view({"appId": "42"}, store, today)
        self.assertEqual((view["name"], view["days"]), ("Big Game", 79))
        vague = {"name": "Later", "date": "Q3 2027", "comingSoon": True}
        self.assertEqual(o.countdown_view({"appId": "7"}, vague, today)["text"], "Q3 2027")
        self.assertTrue(o.countdown_view({"releaseDate": "2026-12-01"}, None, today)["out"])
        self.assertEqual(o.countdown_view({}, None, today)["reason"], "noDate")
        self.assertEqual(o.countdown_view({"appId": "7"}, None, today)["reason"], "loading")
        self.assertEqual(o.SteamRelease(lambda url: {"7": {"success": False}}).read(7)["error"], "noApp")
        self.assertEqual(o.parse_release("Mar 12, 2027"), datetime.date(2027, 3, 12))


if __name__ == "__main__":
    unittest.main()
