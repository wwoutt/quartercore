# Tests for the widget options of 0.39: pick lists, own levels, lines, clocks and the card look
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later

import datetime
import unittest

from quartercore import desktopwidgets as desktop
from quartercore import edge as e
from quartercore import edgelayout
from quartercore import netwidgets as net
from quartercore import notewidgets as notes
from quartercore import widgetviews as views

FOUND = {
    "outputs": [{"name": "alsa_output.speakers", "description": "Speakers", "default": True},
                {"name": "alsa_output.hdmi", "description": "HDMI"},
                {"name": "bluez_output.headset", "description": "Headset"}],
    "inputs": [{"name": "alsa_input.webcam", "description": "Webcam", "default": True},
               {"name": "alsa_input.headset", "description": "Headset mic", "mute": True, "volume": 70}],
    "streams": [{"name": "1", "app": "Firefox"}, {"name": "2", "app": "System Sounds"}],
}


class PickTest(unittest.TestCase):
    def test_parse_pick(self):
        self.assertEqual(desktop.parse_pick("a=Own name\n\n b \nc=  "), {"a": "Own name", "b": "", "c": ""})
        self.assertEqual(desktop.parse_pick(None), {})

    def test_outputs_ticked_and_renamed(self):
        view = desktop.outputs_view(FOUND, "bluez_output.headset=Koptelefoon\nalsa_output.speakers")
        self.assertEqual([o["description"] for o in view["outputs"]], ["Speakers", "Koptelefoon"])

    def test_none_ticked_shows_all(self):
        self.assertEqual(len(desktop.outputs_view(FOUND, "")["outputs"]), 3)

    def test_devices_with_picked_inputs(self):
        view = desktop.devices_view(FOUND, True, "alsa_output.hdmi", "alsa_input.headset=Mic")
        self.assertEqual([(d["kind"], d["description"]) for d in view["devices"]],
                         [("output", "HDMI"), ("input", "Mic")])

    def test_hide_programs(self):
        view = desktop.streams_view(FOUND, "system sounds")
        self.assertEqual([s["app"] for s in view["streams"]], ["Firefox"])


class MicrophoneTest(unittest.TestCase):
    def test_level_view_follows_the_chosen_microphone(self):
        self.assertEqual(net.mic_view(True, FOUND, "alsa_input.headset")["name"], "Headset mic")
        self.assertEqual(net.mic_view(True, FOUND)["name"], "Webcam")
        self.assertEqual(net.mic_view(True, FOUND, "gone")["reason"], "noMicrophone")

    def test_capture_command_takes_the_device(self):
        which = {"parec": "/usr/bin/parec"}.get
        self.assertIn("--device=alsa_input.headset", net.mic_command(which, "alsa_input.headset"))
        self.assertIn("--device=@DEFAULT_SOURCE@", net.mic_command(which, "bad name; rm"))
        record = net.mic_command({"pw-record": "/usr/bin/pw-record"}.get, "alsa_input.headset")
        self.assertEqual(record[1:3], ["--target", "alsa_input.headset"])

    def test_capture_switches_device(self):
        class Popen:
            def __init__(self, *a, **k):
                pass

            def terminate(self):
                pass
        mic = net.MicCapture(which={"parec": "/usr/bin/parec"}.get, popen=Popen)
        mic.use("alsa_input.headset")
        self.assertEqual(mic.device, "alsa_input.headset")
        self.assertIn("--device=alsa_input.headset", mic.command)

    def test_mute_widget_reads_a_named_source(self):
        calls = []

        def run(args):
            calls.append(args)
            return "Mute: yes" if "get-source-mute" in args else "Volume: front-left: 45000 /  69% / -9 dB"
        mic = views.Microphone(run=run, which=lambda name: "/usr/bin/" + name)
        self.assertEqual(mic.read("alsa_input.headset"), (0.69, True))
        self.assertEqual(calls[0], ["pactl", "get-source-mute", "alsa_input.headset"])
        mic.toggle("alsa_input.headset")
        self.assertEqual(calls[-1], ["pactl", "set-source-mute", "alsa_input.headset", "toggle"])


class StorageTest(unittest.TestCase):
    DATA = [{"MountPoint": "/", "UsedPercent": 95}, {"MountPoint": "/home", "UsedPercent": 40},
            {"MountPoint": "/var", "UsedPercent": 10}]

    def test_several_mounts_with_own_names(self):
        rows = e.storage_rows(self.DATA, {"mounts": "/home=Home\n/", "fullAt": 90})
        self.assertEqual([(r["mountPoint"], r["full"]) for r in rows], [("/", True), ("Home", False)])

    def test_full_off(self):
        self.assertFalse(e.storage_rows(self.DATA, {"fullAt": 0})[0]["full"])


class ClockTest(unittest.TestCase):
    def test_clock_text(self):
        moment = datetime.datetime(2026, 12, 27, 21, 5, 9)
        self.assertEqual(notes.clock_text(moment), "21:05")
        self.assertEqual(notes.clock_text(moment, seconds=True), "21:05:09")
        self.assertEqual(notes.clock_text(moment, twelve=True), "9:05 PM")
        self.assertEqual(notes.clock_text(moment.replace(hour=0), seconds=True, twelve=True), "12:05:09 AM")


class SettingsTest(unittest.TestCase):
    def test_old_saved_settings_still_pass(self):
        # A layout saved before these options: the defaults fill the new fields in
        for widget_id in (1, 3, 4, 5, 6, 11, 15, 16, 19, 21, 22, 31, 41, 45, 48, 55, 64, 66, 73, 77, 78, 79, 80, 81, 82, 83, 89, 91, 103, 105, 106, 110, 112, 113):
            saved = {k: v for k, v in e.WIDGET_DEFAULTS[widget_id].items()}
            self.assertIsNone(edgelayout.check_settings(e.widget_settings(widget_id, saved)), widget_id)

    def test_wrong_choice_is_refused(self):
        settings = e.widget_settings(1)
        settings["hourFormat"] = "13"
        self.assertIsNotNone(edgelayout.check_settings(settings))

    def test_every_widget_has_the_card_options(self):
        names = {f["name"] for f in edgelayout.fields("xeneon-swap")}
        self.assertTrue({"hideTitle", "titleAlign", "cardColor", "cardOpacity", "cardBorder"} <= names)


class MoreOptionsTest(unittest.TestCase):
    def test_chosen_media_player_goes_first(self):
        from quartercore import media
        players = {"org.mpris.MediaPlayer2.firefox.instance_1_9": {"playing": True},
                   "org.mpris.MediaPlayer2.spotify": {"playing": False}}
        self.assertEqual(media.choose(players)[0], "org.mpris.MediaPlayer2.firefox.instance_1_9")
        self.assertEqual(media.choose(players, "spotify")[0], "org.mpris.MediaPlayer2.spotify")
        self.assertEqual(media.choose(players, "vlc")[0], "org.mpris.MediaPlayer2.firefox.instance_1_9")
        self.assertEqual(media.short_name("org.mpris.MediaPlayer2.firefox.instance_1_9"), "firefox")

    def test_several_batteries_and_own_level(self):
        tray = {"battery": {"A": {"Device": "Headset", "Level": 25}, "B": {"Device": "Mouse", "Level": 80},
                            "C": {"Device": "Pad", "Level": 5}}}
        rows = e.battery_rows(tray, {"batteries": "A=Koptelefoon\nC", "lowAt": 30})
        self.assertEqual([(r["name"], r["low"]) for r in rows], [("Koptelefoon", True), ("Pad", True)])

    def test_disks_picked(self):
        from quartercore import systemwidgets as system
        view = system.disk_activity_view({"nvme0n1": (1, 2), "sda": (3, 4)}, {"sda": "WD"}, "sda=Games")
        self.assertEqual([d["name"] for d in view["disks"]], ["Games"])

    def test_only_running_containers(self):
        from quartercore import hostwidgets as host
        found = {"tool": "podman", "containers": [{"name": "a", "state": "running", "status": "Up"},
                                                  {"name": "b", "state": "exited", "status": "Exited (0)"}]}
        view = host.containers_view(found, True)
        self.assertEqual(([c["name"] for c in view["containers"]], view["count"], view["running"]), (["a"], 2, 1))

    def test_hidden_network_devices(self):
        rows = [{"ip": "192.168.1.2", "mac": "aa:bb:cc:dd:ee:ff", "online": True},
                {"ip": "192.168.1.3", "mac": "11:22:33:44:55:66", "online": True}]
        view = net.neighbours_view(rows, {"hidden": "AA:BB:CC:DD:EE:FF"})
        self.assertEqual([d["ip"] for d in view["devices"]], ["192.168.1.3"])

    def test_several_news_feeds(self):
        from quartercore import infowidgets as info
        feeds = {"https://a/rss": "<rss><channel><title>A</title><item><title>old</title>"
                                  "<pubDate>Mon, 21 Dec 2026 10:00:00 GMT</pubDate></item></channel></rss>",
                 "https://b/rss": "<rss><channel><title>B</title><item><title>new</title>"
                                  "<pubDate>Tue, 22 Dec 2026 10:00:00 GMT</pubDate></item></channel></rss>"}

        def get(url, **_k):
            if url not in feeds:
                raise OSError("down")
            return feeds[url].encode(), {}
        self.assertEqual(info.feed_urls("https://a/rss  https://b/rss\nnot-a-link"), ["https://a/rss", "https://b/rss"])
        found = info.fetch_feeds(["https://a/rss", "https://b/rss", "https://c/rss"], 5, get)
        self.assertEqual([(i["title"], i["source"]) for i in found["items"]], [("new", "B"), ("old", "A")])
        self.assertEqual(info.feed_url("https://a/rss https://b/rss"), "https://a/rss")

    def test_departures_lines_and_direction(self):
        from quartercore import aroundwidgets as around
        found = {"departures": [{"line": "12", "to": "Centraal", "mode": "BUS", "time": 1000},
                                {"line": "55", "to": "Zuid", "mode": "BUS", "time": 1001},
                                {"line": "12", "to": "Noord", "mode": "BUS", "time": 1002}]}
        view = around.departures_view({"stop": "x", "lines": "12, 7", "towards": "centr"}, found, now=900)
        self.assertEqual([(d["line"], d["to"]) for d in view["departures"]], [("12", "Centraal")])

    def test_calendar_cells_have_week_numbers(self):
        cells = e.calendar_days(2026, 12, False, datetime.datetime(2026, 12, 27))
        self.assertEqual(cells[0]["week"], 49)     # Monday 30 November 2026


class ThirdRoundTest(unittest.TestCase):
    def test_memory_red_level(self):
        data = {"Total": 100, "UsedPercent": 92}
        self.assertTrue(e.memory_view(data, 90)["full"])
        self.assertFalse(e.memory_view(data, 0)["full"])

    def test_hidden_processes(self):
        rows = [{"name": n, "cpu": 1.0, "memory": 1} for n in ("kwin_wayland", "game", "Xwayland", "steam")]
        view = e.processes_view(rows, {"hide": "KWin_Wayland, xwayland", "count": 1})
        self.assertEqual([r["name"] for r in view["rows"]], ["game"])

    def test_journal_leaves_programs_out(self):
        from quartercore import hostwidgets as host
        entries = [{"source": "kernel", "message": "a", "time": 1}, {"source": "pipewire", "message": "b", "time": 2}]
        view = host.journal_view(entries, 1, hide={"pipewire"})
        self.assertEqual((view["count"], view["latest"][0]["source"]), (1, "kernel"))

    def test_windows_hidden(self):
        windows = [{"id": "1", "app": "org.kde.plasmashell", "title": "x"}, {"id": "2", "app": "firefox", "title": "y"}]
        view = desktop.windows_view(windows, "kwin", 8, desktop.name_set("org.kde.plasmashell"))
        self.assertEqual([w["id"] for w in view["windows"]], ["2"])

    def test_hide_finished_tasks(self):
        from quartercore import deskwidgets as desk
        items = [{"uid": "1", "summary": "a", "status": "completed"}, {"uid": "2", "summary": "b"}]
        view = desk.tasks_view(items, "local", hide_done=True)
        self.assertEqual(([t["uid"] for t in view["tasks"]], view["open"]), (["2"], 1))

    def test_hide_delivered_parcels(self):
        from quartercore import hawidgets as haw
        states = {"sensor.a": {"state": "Bezorgd", "attributes": {}}, "sensor.b": {"state": "Onderweg", "attributes": {}}}
        view = haw.parcels_view({"parcelEntities": "sensor.a sensor.b", "hideDelivered": True}, states, True)
        self.assertEqual([p["status"] for p in view["parcels"]], ["Onderweg"])


class FourthRoundTest(unittest.TestCase):
    def test_friends_filter(self):
        from quartercore import playwidgets as play
        found = {"friends": [{"name": "a", "game": "Doom", "state": "online"}, {"name": "b", "game": "", "state": "online"},
                             {"name": "c", "game": "", "state": "offline"}]}
        self.assertEqual([f["name"] for f in play.friends_view(found, "online")["friends"]], ["a", "b"])
        self.assertEqual([f["name"] for f in play.friends_view(found, "playing")["friends"]], ["a"])

    def test_price_number_and_max_price(self):
        from quartercore import deskwidgets as desk
        self.assertEqual(desk.price_number("12,49€"), 12.49)
        self.assertEqual(desk.price_number("$1,299.00"), 1299.0)
        self.assertEqual(desk.price_number("1.299,00 zł"), 1299.0)
        self.assertEqual(desk.price_number("¥ 1200"), 1200.0)
        self.assertIsNone(desk.price_number("Free"))
        found = {"count": 2, "games": [{"name": "A", "discount": 50, "price": "9,99€", "ends": 0},
                                       {"name": "B", "discount": 60, "price": "39,99€", "ends": 0}]}
        self.assertEqual([g["name"] for g in desk.wishlist_view(found, 1, max_price=20)["deals"]], ["A"])

    def test_desktop_names(self):
        found = {"desktops": [{"id": "a", "name": "Desktop 1"}, {"id": "b", "name": "Desktop 2"},
                              {"id": "c", "name": "Desktop 3"}]}
        view = desktop.desktops_view(found, "Werk, , Games")
        self.assertEqual([d["name"] for d in view["desktops"]], ["Werk", "Desktop 2", "Games"])


if __name__ == "__main__":
    unittest.main()
