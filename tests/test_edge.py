# Tests for the native XENEON EDGE kiosk against the fake OpenLinkHub
# Author: wwoutt (2026-11-10), written by Claude (Anthropic)
# License: GPL-3.0 or later
# Modified by wwoutt, 2026-11-12: running average and step of the GPU load gauge
# Modified by wwoutt, 2026-12-23: fan curve widget (24), AIO widget (25), power supply rails (26), energy costs (27), RGB effects (28), widgets 29-33
#
# Run: python3 -m unittest discover -s tests

import json
import os
import sys
import tempfile
import time
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QCoreApplication, QObject, Signal  # noqa: E402

import fake_openlinkhub  # noqa: E402
from quartercore import edge as e, edgelayout  # noqa: E402
from quartercore.edgeeditor import EdgeEditor  # noqa: E402
from quartercore.backend import Backend  # noqa: E402
from test_backend import wait  # noqa: E402


def TEMP_ENERGY():
    """An energy meter in a temporary folder, so tests never touch the real one."""
    from quartercore.energy import EnergyMeter
    return EnergyMeter(Path(tempfile.mkdtemp()) / "energy.json")


class LayoutTest(unittest.TestCase):
    def test_all_widgets_have_defaults(self):
        # The 16 of OpenLinkHub and Quartercore's own 17-115, each with its own template
        self.assertEqual(sorted(e.WIDGET_DEFAULTS), list(range(1, 116)))
        self.assertEqual(len({w["template"] for w in e.WIDGET_DEFAULTS.values()}), 115)
        from quartercore.edgeeditor import WIDGET_NAMES
        self.assertEqual(sorted(WIDGET_NAMES), sorted(e.WIDGET_DEFAULTS))

    def test_default_layout_follows_the_upstream_page(self):
        items = {i["widgetId"]: i for i in e.build_items(e.default_areas(), None)}
        self.assertEqual(sorted(items), [1, 2, 3, 4, 5, 6, 7, 8, 9])
        self.assertEqual((items[1]["x"], items[1]["w"]), (0, 8))         # left
        self.assertEqual((items[7]["x"], items[7]["y"]), (12, 0))       # rings in pairs
        self.assertEqual((items[3]["x"], items[4]["y"]), (16, 8))       # right
        # The ring pair without widgets below (areas 7 and 8) is filled by growing down
        self.assertEqual(items[8]["h"], 8)

    def test_saved_layout_hidden_and_custom(self):
        areas = [{"areaId": a, "widgetId": w} for a, w in fake_openlinkhub.EDGE_AREAS[2]]
        items = {i["key"]: i for i in e.build_items(areas, fake_openlinkhub.EDGE_LAYOUT_2)}
        self.assertEqual((items["widget:12"]["h"], items["widget:13"]["y"]), (7, 7))
        self.assertNotIn("widget:9", items)                             # hidden
        self.assertEqual(items["custom:crypto-ticker"]["template"], "custom")
        self.assertIn("widget:14", items)                               # not saved yet: upstream place

    def test_settings_overlay_defaults(self):
        s = e.widget_settings(2, {"city": "Amsterdam", "unit": ""})
        self.assertEqual((s["city"], s["unit"], s["template"]), ("Amsterdam", "°C", "xeneon-weather"))

    def test_edge_screen(self):
        class Screen:
            def __init__(self, w, h): self.w, self.h = w, h
            def size(self):
                from PySide6.QtCore import QSize
                return QSize(self.w, self.h)
        self.assertIsNone(e.find_edge_screen([Screen(3840, 2160)]))
        portrait = Screen(720, 2560)
        self.assertIs(e.find_edge_screen([Screen(3840, 2160), portrait]), portrait)


class WidgetDataTest(unittest.TestCase):
    devices = fake_openlinkhub.STATS_DEVICES

    def test_numbers(self):
        self.assertEqual((e.number(27), e.number("27.0 °C"), e.number("686 RPM")), (27.0, 27.0, 686.0))
        self.assertIsNone(e.number(""))
        self.assertEqual(e.to_unit(100, "°F"), 212)

    def test_device_values(self):
        self.assertEqual(e.device_value(self.devices, {"deviceId": "HUB1", "channelId": 2, "unit": "°C"}, True), 26.5)
        self.assertIsNone(e.device_value(self.devices, {"deviceId": "HUB1", "channelId": 1}, True))   # no sensor
        self.assertEqual(e.device_value(self.devices, {"deviceId": "HUB1", "channelId": 1}, False), 700)
        self.assertIsNone(e.device_value(self.devices, {"deviceId": "nope"}, False))

    def test_cooling(self):
        rows = e.cooling_rows(self.devices, {"deviceId": "HUB1", "max": 3000, "unit": "°C"})
        self.assertEqual([r["name"] for r in rows], ["iCUE LINK RX RGB", "iCUE LINK TITAN 360", "Temperature probe"])
        self.assertEqual((rows[1]["temperature"], rows[1]["rpm"], rows[2]["fill"]), ("26.5 °C", "2400 RPM", -1))

    def test_bytes_memory_storage(self):
        self.assertEqual((e.format_bytes(512), e.format_bytes(1536), e.format_bytes(8589934592)),
                         ("512 B", "1.5 KiB", "8.0 GiB"))
        self.assertFalse(e.memory_view({"Total": 0})["available"])
        self.assertEqual(e.memory_view({"Total": 1024, "Used": 512, "UsedPercent": 50})["used"], "512 B")
        rows = e.storage_rows([{"MountPoint": "/"}, {"MountPoint": "/home"}], {"mountPoint": "/home"})
        self.assertEqual([r["mountPoint"] for r in rows], ["/home"])
        temps = e.storage_temperatures([{"Key": "a", "Model": "SSD", "Temperature": 30},
                                        {"Key": "b", "Model": "HDD", "Temperature": None}],
                                       {"storageSensor": "*", "unit": "°F"})
        self.assertEqual(temps, [{"name": "SSD / a", "value": "86.0 °F"}])

    def test_other_batteries(self):
        from quartercore import batteries
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mouse = root / "hid" / "razermouse" / "0003:1532:00A8.000F"
            mouse.mkdir(parents=True)
            for name, text in (("charge_level", "204\n"), ("charge_status", "1\n"), ("device_serial", "PM1\n"),
                               ("device_type", "Razer Naga V2 Pro (Wireless)\n")):
                (mouse / name).write_text(text)
            (root / "hid" / "razermouse" / "0003:1532:00A8.0010").mkdir()       # an interface without a battery
            self.assertEqual(batteries.razer_batteries(root / "hid"),
                             ({"razer:PM1": {"Device": "Razer Naga V2 Pro (Wireless)", "Level": 80, "Charging": True}},
                              False))
            supplies = root / "power_supply"
            for name, scope in (("hidpp_battery_0", "Device"), ("BAT0", "System")):
                d = supplies / name
                d.mkdir(parents=True)
                for f, text in (("scope", scope), ("type", "Battery"), ("capacity", "55"), ("status", "Discharging"),
                                ("manufacturer", "Logitech"), ("model_name", "MX Master 3")):
                    (d / f).write_text(text + "\n")
            self.assertEqual(batteries.kernel_batteries(supplies),
                             {"kernel:hidpp_battery_0": {"Device": "Logitech MX Master 3", "Level": 55, "Charging": False}})
            if os.getuid() != 0:
                (mouse / "charge_level").chmod(0)                                 # not in the group plugdev
                self.assertEqual(batteries.razer_batteries(root / "hid"), ({}, True))

    def test_battery_and_media(self):
        systray = {"battery": {"B": {"Device": "Mouse", "Level": 120}, "A": {"Device": "Headset", "Level": 50}}}
        self.assertEqual(e.battery_rows(systray, {}), [{"name": "Headset", "level": 50, "charging": False, "low": False},
                                                       {"name": "Mouse", "level": 100, "charging": False, "low": False}])
        self.assertEqual(e.battery_rows(systray, {"batteryDevice": "B"})[0]["name"], "Mouse")
        others = {"razer:PM1": {"Device": "Razer Naga V2 Pro", "Level": 80, "Charging": True}}
        self.assertEqual(e.battery_rows(systray, {}, others)[-1], {"name": "Razer Naga V2 Pro", "level": 80, "charging": True, "low": False})
        self.assertEqual(len(e.battery_rows(systray, {"batteryDevice": "razer:PM1"}, others)), 1)
        m = e.media_view({"title": "T", "artists": ["A", "B"], "position": 65, "length": 130})
        self.assertEqual((m["artist"], m["position"], m["progress"]), ("A, B", "1:05", 0.5))
        self.assertFalse(e.media_view("media monitor is not initialized")["available"])

    def test_history(self):
        samples = [(100, 50), (102, None), (104, 60), (120, 70)]
        segments = e.history_path(samples, now=120, minutes=1, maximum=100)
        self.assertEqual(len(segments), 3)                 # split at the gap and after more than 6 s
        self.assertEqual(segments[-1][0], [600.0, round(139 - 0.7 * 138, 2)])

    def test_weather(self):
        data = {"current": {"temperature_2m": 12.4, "weather_code": 0, "is_day": 0, "apparent_temperature": 10},
                "hourly": {"time": ["2026-01-01T09:00", "2026-01-01T11:00"], "temperature_2m": [8, 10]}}
        view = e.weather_view(data, {"city": "Amsterdam", "country": "NL"}, now=datetime(2026, 1, 1, 10))
        self.assertEqual((view["icon"], view["temperature"], view["feelsLike"]), ("🌙", "12", "10°C"))
        self.assertEqual(view["forecast"][0], {"time": "11:00", "temp": "10°"})
        self.assertEqual(view["forecast"][1]["time"], "--:--")
        # Without a given time: the hours count in the city's own time zone
        from datetime import timedelta, timezone
        city_now = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=6)
        hours = [(city_now + timedelta(hours=h)).strftime("%Y-%m-%dT%H:00") for h in range(1, 6)]
        far = e.weather_view({"current": {}, "utc_offset_seconds": -6 * 3600,
                              "hourly": {"time": hours, "temperature_2m": [1, 2, 3, 4, 5]}}, {})
        self.assertEqual([f["temp"] for f in far["forecast"]], ["1°", "2°", "3°", "4°"])
        q = e.weather_query({"latitude": 1, "longitude": 2, "unit": "°F"})
        self.assertEqual((q["temperature_unit"], q["forecast_hours"]), ("fahrenheit", 8))

    def test_calendar(self):
        # November 2026 starts on a Sunday
        monday_first = e.calendar_days(2026, 11, False, datetime(2026, 11, 10))
        self.assertEqual(len(monday_first), 42)
        self.assertEqual((monday_first[0]["day"], monday_first[0]["muted"], monday_first[6]["day"]), (26, True, 1))
        self.assertTrue(monday_first[6 + 9]["today"])
        sunday_first = e.calendar_days(2026, 11, True, datetime(2026, 11, 10))
        self.assertEqual((sunday_first[0]["day"], sunday_first[0]["muted"]), (1, False))
        self.assertTrue(e.calendar_days(2027, 1, False, datetime(2026, 11, 10))[0]["muted"])


class FanCurveTest(unittest.TestCase):
    profiles = fake_openlinkhub.initial_profiles()
    graph = {"0": {"sensor": 0, "points": fake_openlinkhub.PUMP_CURVE},
             "1": {"sensor": 0, "points": fake_openlinkhub.CPU_CURVE}}

    def test_speed_between_points(self):
        points = fake_openlinkhub.CPU_CURVE   # 0:30, 50:40, 80:80, 200:100
        self.assertEqual(e.curve_speed(points, 65), 60)
        self.assertEqual(e.curve_speed(points, -5), 30)
        self.assertEqual(e.curve_speed(points, 250), 100)
        self.assertIsNone(e.curve_speed(points, None))

    def test_view_with_dot(self):
        v = e.fan_curve_view(self.profiles["Normal"], self.graph, 65, {"profile": "Normal", "curve": "fans"})
        self.assertTrue(v["available"])
        self.assertEqual((v["speed"], v["temperature"], v["top"]), ("60 %", "65 °C", 100))
        self.assertAlmostEqual(v["dot"]["x"], 0.65)
        self.assertAlmostEqual(v["dot"]["y"], 0.6)
        # The curve stops at the right edge (100 °C), with the speed there
        self.assertEqual(v["points"][-1]["x"], 1.0)
        self.assertAlmostEqual(v["points"][-1]["y"], (80 + 20 * 20 / 120) / 100)

    def test_liquid_profile_scale_and_pump(self):
        v = e.fan_curve_view(self.profiles["Liquid"], self.graph, 35, {"profile": "Liquid", "curve": "pump"})
        self.assertEqual((v["top"], v["curve"]), (60, "pump"))
        self.assertEqual(v["speed"], "65 %")    # 0:60 .. 70:70

    def test_without_temperature_or_curve(self):
        v = e.fan_curve_view(self.profiles["Normal"], self.graph, None, {"profile": "Normal"})
        self.assertIsNone(v["dot"])
        self.assertEqual(v["speed"], "–")
        self.assertEqual(e.fan_curve_view(self.profiles["Fixed"], {}, 40, {"profile": "Fixed"})["reason"], "noCurve")
        self.assertEqual(e.fan_curve_view(None, None, 40, {})["reason"], "noProfile")

    def test_profile_temperature(self):
        devices = fake_openlinkhub.STATS_DEVICES
        self.assertEqual(e.profile_temperature(e.SENSOR_LIQUID, 50, 60, devices), 26.5)
        self.assertEqual(e.profile_temperature(e.SENSOR_CPU_GPU, 50, 60, devices), 60)
        self.assertEqual(e.profile_temperature(e.SENSOR_CPU_GPU, None, None, devices), None)
        self.assertIsNone(e.profile_temperature(10, 50, 60, devices))   # power supply: not read here


class RgbEffectsTest(unittest.TestCase):
    hub = rgb = None

    def setUp(self):
        self.hub = e.rgb_device(fake_openlinkhub.HUB)
        self.keyboard = {"modes": ["keyboard", "rainbow", "static", "off"], "current": "keyboard", "hub": False,
                         "product": "K100"}

    def test_device(self):
        self.assertEqual((self.hub["modes"], self.hub["current"], self.hub["hub"]), (["static", "rainbow"], "static", True))
        self.assertIsNone(e.rgb_device({"product": "HX1500i"}))

    def test_view(self):
        v = e.rgb_effects_view({"HUB1": self.hub, "KB1": self.keyboard}, {})
        self.assertEqual([x["name"] for x in v["effects"]], ["keyboard", "rainbow", "static", "off"])
        self.assertEqual({x["name"]: x["devices"] for x in v["effects"]}["rainbow"], 2)
        chosen = e.rgb_effects_view({"HUB1": self.hub, "KB1": self.keyboard}, {"effects": "static, nope,rainbow"}, "rainbow")
        self.assertEqual(([x["name"] for x in chosen["effects"]], chosen["active"]), (["static", "rainbow"], "rainbow"))
        self.assertEqual(e.rgb_effects_view(None, {})["reason"], "noOpenLinkHub")
        self.assertEqual(e.rgb_effects_view({}, {})["reason"], "noDevices")


class EnergyTest(unittest.TestCase):
    def meter(self):
        from quartercore.energy import EnergyMeter
        self.now = 0.0
        self.path = Path(tempfile.mkdtemp()) / "energy.json"
        return EnergyMeter(self.path, clock=lambda: self.now)

    def test_counts_and_saves(self):
        from datetime import date
        from quartercore.energy import EnergyMeter
        m = self.meter()
        day = date(2026, 12, 23)                  # a Wednesday
        m.add(500, day)                           # first sample: nothing yet
        for _ in range(36):                       # 500 W for 72 s = 0.01 kWh
            self.now += 2
            m.add(500, day)
        self.assertAlmostEqual(m.totals(day)["today"], 0.01)
        self.assertTrue(self.path.exists())       # saved after a minute
        m.days["2026-12-21"] = 1.0                # Monday: this week
        m.days["2026-12-01"] = 2.0                # this month
        m.days["2026-11-30"] = 4.0                # last month
        t = m.totals(day)
        self.assertAlmostEqual(t["week"], 1.01)
        self.assertAlmostEqual(t["month"], 3.01)
        m.save()
        self.assertAlmostEqual(EnergyMeter(self.path).totals(day)["month"], 3.01)

    def test_gaps_are_skipped(self):
        m = self.meter()
        m.add(500)
        self.now += 300                           # asleep for 5 minutes
        m.add(500)
        self.assertEqual(sum(m.days.values()), 0)

    def test_view(self):
        v = e.energy_view(True, {"today": 1.5, "week": 3, "month": 10}, {"pricePerKwh": 0.3, "currency": "€"})
        self.assertEqual(v["rows"][0], {"period": "today", "kwh": "1.50 kWh", "cost": "€ 0.45"})
        self.assertFalse(e.energy_view(False, {"today": 0, "week": 0, "month": 0}, {})["available"])
        # Without the power supply now, the totals so far still show
        self.assertTrue(e.energy_view(False, {"today": 0, "week": 1, "month": 1}, {})["available"])


class RailsTest(unittest.TestCase):
    def test_nominal_volts(self):
        self.assertEqual([e.nominal_volts(n) for n in ("12V Rail", "5V Rail", "3.3V Rail", "3,3 V", "Fan")],
                         [12.0, 5.0, 3.3, 3.3, None])

    def test_view(self):
        from quartercore.backend import psu_view
        psu = psu_view({
            "product": "HX1500i", "devices": {
                "5": {"channelId": 5, "name": "12V Rail", "volts": 12.15, "amps": 7.25, "watts": 82, "HasVolts": True},
                "6": {"channelId": 6, "name": "5V Rail", "volts": 4.70, "amps": 2, "watts": 10, "HasVolts": True}}})
        v = e.rails_view(psu)
        rows = {r["name"]: r for r in v["rows"]}
        self.assertEqual((rows["12V Rail"]["volts"], rows["12V Rail"]["deviation"], rows["12V Rail"]["warning"]),
                         ("12.15 V", "+1.3 %", False))
        self.assertTrue(rows["5V Rail"]["warning"])                   # 4.70 V is 6 % low
        self.assertAlmostEqual(rows["12V Rail"]["share"], 82 / 92)
        self.assertFalse(e.rails_view(None)["available"])


class AioTest(unittest.TestCase):
    devices = fake_openlinkhub.STATS_DEVICES

    def test_finds_the_aio(self):
        self.assertEqual(e.find_aio(self.devices), ("iCUE LINK TITAN 360", 26.5, 2400))
        self.assertIsNone(e.find_aio(self.devices, "OTHER"))
        self.assertIsNone(e.find_aio({}))

    def test_fans_are_no_aio(self):
        def channel(name, temperature, speed):
            return {"Device": name, "TemperatureString": "%.1f °C" % temperature, "Temperature": temperature, "Speed": speed}
        # OpenLinkHub gives fans without a sensor 0.0 °C; QX fans do have a sensor
        devices = {"HUB": {"Devices": {
            "1": channel("iCUE LINK RX RGB", 0, "686 RPM"), "2": channel("iCUE LINK QX RGB", 31.5, "2500 RPM"),
            "19": channel("iCUE LINK TITAN 360", 26.3, "2372 RPM")}}}
        self.assertEqual(e.find_aio(devices), ("iCUE LINK TITAN 360", 26.3, 2372))
        self.assertIsNone(e.find_aio({"HUB": {"Devices": {"1": channel("iCUE LINK RX RGB", 0, "686 RPM")}}}))
        real = e.real_temperatures(devices)["HUB"]["Devices"]
        self.assertEqual([real[c]["TemperatureString"] for c in ("1", "2", "19")], ["", "31.5 °C", "26.3 °C"])
        self.assertEqual(real["1"]["Speed"], "686 RPM")
        self.assertIsNone(e.device_value(e.real_temperatures(devices), {"deviceId": "HUB", "channelId": 1, "unit": "°C"}, True))
        self.assertIsNone(e.real_temperatures(None))

    def test_view(self):
        v = e.aio_view(("TITAN", 41.0, 2400), [20, 32.5, 45], {"warnAt": 40, "unit": "°C"})
        self.assertEqual((v["liquid"], v["pump"], v["warning"]), ("41.0 °C", "2400 RPM", True))
        self.assertEqual(v["history"], [0.0, 0.5, 1.0])
        self.assertEqual(e.aio_view(("TITAN", 30.0, None), [], {"unit": "°F"})["liquid"], "86.0 °F")
        self.assertFalse(e.aio_view(None, [], {})["available"])


class RunningAverageTest(unittest.TestCase):
    def test_averages_the_last_readings(self):
        values = []
        self.assertEqual([e.running_average(values, v, size=3) for v in (30, 15, 15, 30, 15)],
                         [30, 22, 20, 20, 20])
        self.assertEqual(len(values), 3)

    def test_no_reading_resets(self):
        values = [40, 40]
        self.assertIsNone(e.running_average(values, None))
        self.assertEqual(e.running_average(values, 10), 10)

    def test_steady_ignores_small_changes(self):
        shown = None
        seen = []
        for v in (20, 21, 22, 19, 23, 40, 38, None, 5):
            shown = e.steady(shown, v, step=3)
            seen.append(shown)
        self.assertEqual(seen, [20, 20, 20, 20, 23, 40, 40, None, 5])


class FakeSensors:
    """Stands in for quartercore.sensors, so the tests don't depend on this computer."""

    class CpuLoad:
        def read(self):
            return 12.0

    class GpuReader(QObject):
        updated = Signal()

        def __init__(self, parent=None):
            super().__init__(parent)
            self.temperature = self.load = None

        def refresh(self):
            self.temperature, self.load = 78.0, 12.0
            self.updated.emit()

    @staticmethod
    def cpu_temperature():
        return 41.0

    @staticmethod
    def memory_usage():
        return {"Total": 34359738368, "Used": 8589934592, "Available": 25769803776, "UsedPercent": 25,
                "SwapTotal": 0, "SwapUsed": 0, "SwapPercent": 0}

    @staticmethod
    def storage_usage():
        return [{"MountPoint": "/", "Device": "/dev/nvme0n1p3", "Filesystem": "btrfs", "Total": 100,
                 "Used": 25, "Available": 75, "UsedPercent": 25.0, "AvailableData": True}]

    @staticmethod
    def storage_temperatures():
        return [{"Key": "hwmon1", "Model": "Test SSD", "Temperature": 30}]


class FakeMedia(QObject):
    updated = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.playing = None
        self.actions = []

    def refresh(self):
        self.playing = {"playing": True, "title": "Song", "artists": ["Artist"], "position": 65, "length": 200}
        self.updated.emit()

    def control(self, action):
        self.actions.append(action)


class EdgeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance() or QCoreApplication([])

    def start(self, variant=1, olh_layout=True):
        os.environ["FAKE_EDGE"] = str(variant)
        self.server, self.url, self.state = fake_openlinkhub.start()
        if not olh_layout:
            self.state.edge = None
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "xeneon-edge.json"
        self.backend = Backend(self.url)
        self.media = FakeMedia()
        self.edge = e.Edge(self.backend, sensors=FakeSensors, media=self.media, energy=TEMP_ENERGY())
        self.edge.weather_url = self.url + "/weather"
        self.messages = []
        self.backend.notify.connect(lambda text, ok: self.messages.append((text, ok)))
        self.editor = EdgeEditor(self.backend, self.edge, path=self.path)

    def tearDown(self):
        self.edge.setActive(False)
        self.server.shutdown()
        self.tmp.cleanup()
        os.environ.pop("FAKE_EDGE", None)

    def data(self, widget_id):
        return self.edge.data.get("widget:%d" % widget_id, {})

    def test_first_start_takes_over_openlinkhub(self):
        self.start(1)
        self.assertTrue(wait(lambda: self.path.exists()))
        self.assertEqual(len(self.edge.items), 11)
        settings = {i["widgetId"]: i["settings"] for i in self.edge.items}
        self.assertEqual(settings[10]["headerText"], "Pump")            # from the device profile
        self.assertEqual(settings[6]["max"], 95)                        # upstream default
        self.assertEqual(json.loads(self.path.read_text())["version"], 1)

    def test_first_start_without_openlinkhub_layout(self):
        self.start(1, olh_layout=False)
        self.assertTrue(wait(lambda: "/api/xeneonLayout" in self.state.gets))
        self.assertEqual(sorted(i["widgetId"] for i in self.edge.items), [1, 2, 3, 4, 5, 6, 7, 8, 9])
        self.assertFalse(self.path.exists())                            # nothing saved until the user does

    def test_saved_layout_wins(self):
        self.tmp_layout = edgelayout.default_layout()
        self.tmp_layout["items"] = self.tmp_layout["items"][:2]
        self.start(1)
        edgelayout.save(self.tmp_layout, self.path)
        editor = EdgeEditor(self.backend, self.edge, path=self.path)
        self.assertEqual([i["widgetId"] for i in self.edge.items], [1, 2])
        self.assertFalse(editor.dirty)

    def test_widgets_and_data(self):
        self.start(1)
        self.assertTrue(wait(lambda: len(self.edge.items) == 11))
        self.edge.setActive(True)
        self.assertTrue(wait(lambda: self.data(6).get("value") == 41 and self.data(9).get("value") == 12
                             and self.data(8).get("value") == 78
                             and self.data(10).get("value") == 26.5 and self.data(11).get("value") == 700))
        self.assertTrue(wait(lambda: self.data(3).get("title") == "Song" and len(self.data(4).get("rows", [])) == 2))
        self.assertTrue(wait(lambda: self.data(2).get("location") == "Amsterdam, Netherlands", 5000))
        self.assertEqual(self.data(2)["condition"], "Overcast")
        # CPU and GPU are read by Quartercore itself now
        self.assertNotIn("/api/cpuTemp/clean", self.state.gets)
        self.assertNotIn("/api/stats/memory", self.state.gets)

    def test_fan_curve_widget(self):
        self.start(1)
        self.assertTrue(wait(lambda: len(self.edge.items) == 11))
        self.editor.setHidden("widget:9", True)
        self.editor.add(24)
        self.editor.save()
        self.assertTrue(wait(lambda: "widget:24" in {i["key"] for i in self.edge.items}))
        self.edge.setActive(True)
        # Normal follows the CPU (41 °C): 0:30 .. 50:40 gives 38 %
        self.assertTrue(wait(lambda: self.data(24).get("speed") == "38 %"))
        self.assertEqual(self.data(24)["temperature"], "41 °C")
        self.editor.refreshChoices()
        self.assertTrue(wait(lambda: "Normal" in [c["value"] for c in self.editor.choices("fanProfile", "")]))
        self.assertNotIn("aioCriticalTemperature", [c["value"] for c in self.editor.choices("fanProfile", "")])

    def test_rgb_effects_widget(self):
        self.start(1)
        self.backend.refresh()
        self.backend.refreshDevices()
        self.assertTrue(wait(lambda: len(self.edge.items) == 11 and self.backend.devices and self.backend.connected))
        self.editor.setHidden("widget:9", True)
        self.editor.add(28)
        self.editor.save()
        self.edge.setActive(True)
        self.assertTrue(wait(lambda: "rainbow" in [x["name"] for x in self.data(28).get("effects", [])]))
        self.edge.setRgbEffect("rainbow")
        self.assertEqual(self.data(28)["active"], "rainbow")
        self.assertTrue(wait(lambda: self.state.keyboard["DeviceProfile"]["RGBProfile"] == "rainbow"))
        hub = lambda: [r for r in self.state.requests if r[1] == "/api/color" and r[2].get("deviceId") == "HUB1"]
        self.assertTrue(wait(lambda: len(hub()) == 2))                 # both RGB channels, not the probe
        self.assertEqual({r[2]["profile"] for r in hub()}, {"rainbow"})

    def test_device_widgets_29_to_33(self):
        self.start(1)
        self.backend.refresh()
        self.backend.refreshDevices()
        self.assertTrue(wait(lambda: len(self.edge.items) == 11 and self.backend.devices and self.backend.connected))
        for key in ("widget:9", "widget:8", "widget:7", "widget:6", "widget:3", "widget:4"):
            self.editor.setHidden(key, True)
        for widget_id in (29, 30, 32, 33):
            self.editor.add(widget_id)
        self.editor.save()
        self.edge.setActive(True)
        self.assertTrue(wait(lambda: self.data(29).get("available") and self.data(30).get("available")
                             and self.data(33).get("available") and "low" in self.data(32)))
        self.assertEqual(self.data(30)["serial"], "HS1")
        self.assertFalse(self.data(33)["quiet"])
        # Brightness: every device with a brightness slider, not the XENEON EDGE screen
        self.edge.setAllBrightness(40)
        self.assertEqual(self.data(29)["value"], 40)
        sent = lambda: {r[2]["deviceId"] for r in self.state.requests if r[1] == "/api/brightness/gradual"}
        self.assertTrue(wait(lambda: {"HUB1", "HS1"} <= sent()))
        self.assertNotIn("EDGE1", sent())
        # Sidetone and quiet mode
        self.edge.setHeadsetSidetone("HS1", True)
        self.assertTrue(wait(lambda: self.state.headset["DeviceProfile"]["SideTone"] == 1))
        self.edge.toggleQuietMode()
        speeds = lambda: [r[2] for r in self.state.requests if r[1] == "/api/speed" and r[2]["deviceId"] == "HUB1"]
        self.assertTrue(wait(lambda: len(speeds()) == 2))
        self.assertEqual({r["profile"] for r in speeds()}, {"Quiet"})

    def test_widgets_34_to_38(self):
        self.start(1)
        self.backend.refresh()
        self.backend.refreshDevices()
        self.assertTrue(wait(lambda: len(self.edge.items) == 11 and self.backend.devices and self.backend.connected))
        for key in ("widget:9", "widget:8", "widget:7", "widget:6", "widget:3", "widget:4"):
            self.editor.setHidden(key, True)
        for widget_id in (34, 35, 36, 37, 38):
            self.editor.add(widget_id)
        self.editor.save()
        self.edge.setActive(True)
        self.assertTrue(wait(lambda: all(self.data(i).get("available") for i in (34, 35, 36))
                             and "cores" in self.data(37)))
        self.assertEqual(len(self.data(34)["fans"]), 2)
        self.assertEqual(len(self.data(35)["sensors"]), 2)
        self.assertIn({"name": "iCUE LINK System Hub", "firmware": "1.0"}, self.data(36)["devices"])

    def test_widgets_39_to_43(self):
        # Read-only: /proc, /sys, UDisks2 and systemctl of the computer running the tests
        self.start(1)
        self.assertTrue(wait(lambda: len(self.edge.items) == 11))
        for key in ("widget:9", "widget:8", "widget:7", "widget:6", "widget:3", "widget:4"):
            self.editor.setHidden(key, True)
        for widget_id in (39, 40, 41, 42, 43):
            self.editor.add(widget_id)
        self.editor.save()
        self.edge.setActive(True)
        self.assertTrue(wait(lambda: all(self.data(i).get("reason") != "loading" for i in (40, 43))
                             and "available" in self.data(41) and "available" in self.data(42), 15000))
        self.assertIn("available", self.data(39))
        if self.data(43)["available"]:
            self.assertEqual([r["name"] for r in self.data(43)["services"]], ["OpenLinkHub", "quartercore-core"])

    def test_widgets_44_to_48(self):
        # The package managers are not asked: that would use the network
        from quartercore import hostwidgets
        self.start(1)
        self.assertTrue(wait(lambda: len(self.edge.items) == 11))
        self.edge._updates = hostwidgets.Updates(run=lambda args: (0, ""), which=lambda name: name == "flatpak",
                                                 ostree=lambda: False)
        for key in ("widget:9", "widget:8", "widget:7", "widget:6", "widget:3", "widget:4"):
            self.editor.setHidden(key, True)
        for widget_id in (44, 45, 46, 47, 48):
            self.editor.add(widget_id)
        self.editor.save()
        self.edge.setActive(True)
        self.assertTrue(wait(lambda: all(self.data(i).get("reason") != "loading" and "available" in self.data(i)
                                         for i in (44, 45, 46, 47, 48)), 15000))
        self.assertEqual(self.data(44)["rows"], [{"name": "Flatpak", "count": 0, "image": False}])

    def test_desk_widgets_66_to_68(self):
        from quartercore import deskwidgets as desk
        self.start(1)
        self.assertTrue(wait(lambda: len(self.edge.items) == 11))
        self.edge._local_tasks = desk.LocalTasks(Path(self.tmp.name) / "tasks.json")
        sent = []
        desk_notify, desk.desktop_notify = desk.desktop_notify, lambda *a: sent.append(a)
        self.addCleanup(setattr, desk, "desktop_notify", desk_notify)
        for key in ("widget:9", "widget:8", "widget:7", "widget:6", "widget:3", "widget:4"):
            self.editor.setHidden(key, True)
        for widget in (66, 67, 68):
            self.editor.add(widget)
        self.editor.save()
        self.edge.setActive(True)
        self.assertTrue(wait(lambda: self.data(66).get("available") and self.data(68).get("available")))
        key = next(i["key"] for i in self.edge._all() if i["template"] == "xeneon-tasks")
        self.edge.addTask(key, "Water plants")
        task = self.data(66)["tasks"][0]
        self.assertEqual(task["summary"], "Water plants")
        self.edge.toggleTask(key, task["uid"], False)
        self.assertTrue(self.data(66)["tasks"][0]["done"])
        self.edge.pomodoroToggle()
        self.assertTrue(self.data(67)["running"])
        self.edge._pomodoro.ends = time.time() - 1          # the work period is over
        self.assertTrue(wait(lambda: self.data(67)["phase"] == "short" and sent))
        self.edge.addTimer(1.0)
        self.assertEqual(self.data(68)["presets"], [1, 5, 10, 25])
        self.assertEqual(len(self.data(68)["timers"]), 1)

    def test_note_widgets_69_to_73(self):
        from quartercore import notewidgets as notes
        self.start(1)
        self.assertTrue(wait(lambda: len(self.edge.items) == 11))
        self.edge._notes = notes.Notes(Path(self.tmp.name) / "notes.json")
        self.edge._ics = notes.IcsCalendar(lambda url: "BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART:20991231T100000Z\n"
                                                       "DTEND:20991231T110000Z\nSUMMARY:Far away\nEND:VEVENT\n"
                                                       "END:VCALENDAR\n")
        for key in ("widget:9", "widget:8", "widget:7", "widget:6", "widget:3", "widget:4"):
            self.editor.setHidden(key, True)
        for widget in (69, 71, 73):
            self.editor.add(widget)
        self.editor.save()
        item = next(i for i in self.edge._all() if i["template"] == "xeneon-appointment")
        item["settings"]["icsUrl"] = "https://calendar.example/feed.ics"
        self.edge.setActive(True)
        self.assertTrue(wait(lambda: self.data(69).get("available") and self.data(73).get("available")))
        self.assertEqual(len(self.data(73)["clocks"]), 3)
        key = next(i["key"] for i in self.edge._all() if i["template"] == "xeneon-notes")
        self.edge.saveNote(key, "remember this")
        self.assertTrue(wait(lambda: self.data(69)["text"] == "remember this"))
        # The event is decades away: further than the 60 days the widget looks ahead
        self.assertTrue(wait(lambda: self.data(71).get("available") and self.data(71)["next"] is None))

    def test_launch_widgets_74_to_78(self):
        from quartercore import launchwidgets as launch
        started = []
        start, launch.start_detached = launch.start_detached, lambda words: started.append(words) or True
        self.addCleanup(setattr, launch, "start_detached", start)
        self.start(1)
        self.assertTrue(wait(lambda: len(self.edge.items) == 11))
        for key in ("widget:9", "widget:8", "widget:7", "widget:6", "widget:3", "widget:4"):
            self.editor.setHidden(key, True)
        for widget in (74, 75, 77):
            self.editor.add(widget)
        self.editor.save()
        item = next(i for i in self.edge._all() if i["template"] == "xeneon-shortcuts")
        item["settings"]["buttons"] = "Files=run:dolphin --new-window | Copy=keys:ctrl+c"
        self.edge.setActive(True)
        self.assertTrue(wait(lambda: self.data(74).get("available") and self.data(77).get("available")))
        self.assertEqual(self.data(74)["iso"], datetime.now().strftime("%Y-%m-%d"))
        self.assertEqual(self.data(75)["reason"], "noDate")
        self.edge.pressShortcut(item["key"], 0)
        self.assertEqual(started, [["dolphin", "--new-window"]])
        self.edge.pressShortcut(item["key"], 9)           # no such button: nothing happens
        self.assertEqual(len(started), 1)

    def test_desktop_widgets_79_to_83(self):
        # Fakes for the window list, the desktops and pactl: the test changes nothing on this computer
        from quartercore import desktopwidgets as desktop
        calls = []

        class Audio:
            def read(self, inputs=False, streams=False):
                return {"outputs": [{"name": "speakers", "description": "Speakers", "volume": 40, "mute": False,
                                     "default": True, "icon": "", "bus": "pci", "headset": False}],
                        "streams": [{"name": "12", "app": "Firefox", "title": "", "icon": "firefox", "volume": 80,
                                     "mute": False, "corked": False, "sink": 1}] if streams else []}

            def set_volume(self, kind, name, percent):
                calls.append(("volume", kind, name, percent))

            def toggle_mute(self, kind, name):
                calls.append(("mute", kind, name))

            def set_default(self, name):
                calls.append(("default", name))

        class Desktops:
            def read(self):
                return {"kind": "kwin", "desktops": [{"id": "a", "name": "One", "current": True},
                                                     {"id": "b", "name": "Two", "current": False}]}

            def switch(self, desktop_id):
                calls.append(("desktop", desktop_id))

        windows = desktop.Windows(connect=False)
        windows.kind, windows.windows = "kwin", [{"id": "{1}", "title": "Editor", "app": "kate", "icon": "kate",
                                                   "minimized": False, "active": True}]
        windows.refresh = lambda: None
        windows.activate = lambda window_id, toggle=True: calls.append(("window", window_id))
        self.start(1)
        self.edge._audio, self.edge._desktops, self.edge._windows = Audio(), Desktops(), windows
        self.assertTrue(wait(lambda: len(self.edge.items) == 11))
        for key in ("widget:9", "widget:8", "widget:7", "widget:6", "widget:3", "widget:4"):
            self.editor.setHidden(key, True)
        for widget in (79, 80, 81, 82, 83):
            self.editor.add(widget)
        self.editor.save()
        self.edge.setActive(True)
        self.assertTrue(wait(lambda: all(self.data(n).get("available") for n in (79, 80, 81, 82, 83))))
        self.assertEqual(self.data(79)["windows"][0]["title"], "Editor")
        self.assertEqual([d["name"] for d in self.data(80)["desktops"]], ["One", "Two"])
        self.assertEqual(self.data(81)["devices"][0]["kind"], "output")
        self.assertEqual(self.data(82)["streams"][0]["app"], "Firefox")
        self.assertTrue(self.data(83)["outputs"][0]["default"])
        self.edge.activateWindow("{1}")
        self.edge.switchDesktop("b")
        self.edge.setVolume("stream", "12", 55)
        self.edge.toggleMute("output", "speakers")
        self.edge.setDefaultOutput("speakers")
        self.assertTrue(wait(lambda: len(calls) == 5))
        self.assertEqual(sorted(calls), sorted([("window", "{1}"), ("desktop", "b"), ("volume", "stream", "12", 55),
                                                ("mute", "output", "speakers"), ("default", "speakers")]))

    def test_media_widgets_84_to_88(self):
        # Fakes for the sound capture, the stream player and the internet: nothing plays or is fetched
        from quartercore import mediawidgets as mediaw
        calls = []

        class Capture:
            present, running = True, False

            def start(self):
                self.running = True

            def stop(self):
                self.running = False

            def bars(self, count):
                return [0.5] * count

        class Player:
            kind = url = ""

            def state(self):
                return {"present": True, "kind": self.kind, "url": self.url, "playing": bool(self.url),
                        "position": 60, "duration": 600, "volume": 70}

            def play(self, kind, url):
                self.kind, self.url = kind, url
                calls.append((kind, url))
                return True

            def stop(self):
                self.kind = self.url = ""
                calls.append("stop")

            def remember(self, every=0):
                pass

        fetch_lyrics, fetch_feeds = mediaw.fetch_lyrics, mediaw.fetch_feeds
        mediaw.fetch_lyrics = lambda key: {"synced": [{"time": 1.0, "text": "Hello"}], "plain": ""}
        mediaw.fetch_feeds = lambda urls, count: {"shows": [mediaw.parse_feed(b"""<rss><channel><title>Show</title>
            <item><title>Ep</title><enclosure url="https://example.org/e.mp3"/></item></channel></rss>""")],
                                                  "errors": 0}
        self.addCleanup(setattr, mediaw, "fetch_lyrics", fetch_lyrics)
        self.addCleanup(setattr, mediaw, "fetch_feeds", fetch_feeds)
        self.start(1)
        Player.progress = mediaw.Progress(Path(self.tmp.name) / "progress.json")
        self.edge._capture, self.edge._player = Capture(), Player()
        self.edge.media_player.playing = {"title": "Song", "artists": ["Band"], "album": "", "length": 100,
                                          "position": 3, "playing": True}
        self.edge.media_player.refresh = lambda: self.edge._media_done()
        self.edge.media_player.players = lambda: ["org.mpris.MediaPlayer2.spotify"]
        self.assertTrue(wait(lambda: len(self.edge.items) == 11))
        for key in ("widget:9", "widget:8", "widget:7", "widget:6", "widget:3", "widget:4"):
            self.editor.setHidden(key, True)
        for widget in (84, 85, 86, 87, 88):
            self.editor.add(widget)
        self.editor.save()
        podcasts = next(i for i in self.edge._all() if i["template"] == "xeneon-podcasts")
        podcasts["settings"]["feeds"] = "https://example.org/feed.xml"
        self.edge.setActive(True)
        self.assertTrue(wait(lambda: all(self.data(n).get("available") for n in (84, 85, 86, 87, 88))))
        self.assertTrue(self.edge._capture.running)
        self.assertTrue(wait(lambda: self.edge.spectrum[:1] == [0.5]))
        self.assertEqual(self.data(85)["synced"][0]["text"], "Hello")
        self.assertTrue(self.data(86)["running"])
        self.assertEqual(self.data(88)["episodes"][0]["title"], "Ep")
        url = self.data(87)["stations"][0]["url"]
        self.edge.playStream("radio", url)
        self.assertTrue(self.data(87)["stations"][0]["playing"])
        self.edge.playStream("podcast", "https://example.org/e.mp3")
        self.assertEqual(self.data(88)["episodes"][0]["progress"], 0.1)
        self.edge.stopStream()
        self.assertEqual(calls, [("radio", url), ("podcast", "https://example.org/e.mp3"), "stop"])
        self.edge.setActive(False)
        self.edge._spectrum_frame()
        self.assertFalse(self.edge._capture.running)

    def test_net_widgets_89_to_93(self):
        # Fakes for the microphone, the network readers and the speed test: nothing is captured or sent
        calls = []

        class Mic:
            present, running, device = True, False, ""

            def use(self, device):
                self.device = device

            def start(self):
                self.running = True

            def stop(self):
                self.running = False

            def level(self):
                return {"rms": 0.4, "peak": 0.6}

        class Reader:
            def __init__(self, found):
                self.found = found

            def read(self):
                return self.found

        class Vpn(Reader):
            def toggle(self, uuid, active):
                calls.append((uuid, active))

        class Speed:
            def view(self):
                return {"available": True, "phase": "idle"}

            def start(self):
                calls.append("speed")

        class Audio:
            def read(self, inputs=False, streams=False):
                return {"outputs": [], "inputs": [{"name": "mic", "description": "Mic", "default": True,
                                                   "mute": False, "volume": 50}] if inputs else []}
        self.start(1)
        self.edge._mic, self.edge._audio, self.edge._speedtest = Mic(), Audio(), Speed()
        self.edge._neighbours = Reader([{"ip": "10.0.0.2", "mac": "aa:bb", "dev": "eth0", "online": True, "host": ""}])
        self.edge._connection = Reader({"wifi": None, "wired": [{"device": "eth0", "type": "ethernet", "name": "W",
                                                                 "speed": 1000, "ip": "10.0.0.5"}]})
        self.edge._vpn = Vpn({"tailscale": None, "connections": [{"name": "Work", "uuid": "u", "type": "vpn",
                                                                  "active": False}]})
        self.assertTrue(wait(lambda: len(self.edge.items) == 11))
        for key in ("widget:9", "widget:8", "widget:7", "widget:6", "widget:3", "widget:4"):
            self.editor.setHidden(key, True)
        for widget in (89, 90, 91, 92, 93):
            self.editor.add(widget)
        self.editor.save()
        self.edge.setActive(True)
        self.assertTrue(wait(lambda: all(self.data(n).get("available") for n in (89, 90, 91, 92, 93))))
        self.assertTrue(wait(lambda: self.data(89).get("device") == "mic"))
        self.assertTrue(wait(lambda: self.edge.micLevel.get("rms") == 0.4))
        self.assertEqual(self.data(91)["online"], 1)
        self.assertEqual(self.data(92)["wired"][0]["speed"], 1000)
        self.assertFalse(self.data(93)["secure"])
        self.edge.startSpeedTest()
        self.edge.toggleVpn("u", False)
        self.assertTrue(wait(lambda: len(calls) == 2))
        self.edge.setActive(False)
        self.edge._spectrum_frame()
        self.assertFalse(self.edge._mic.running)

    def test_homelab_widgets_94_to_98(self):
        # Fakes for the internet, the pings and TrueNAS: nothing is sent anywhere
        from quartercore import homelabwidgets as homelab
        fetch, cameras = homelab.fetch_external, homelab.read_cameras
        homelab.fetch_external = lambda: {"ip": "81.82.83.84", "provider": "Telenet", "asn": "", "city": "",
                                          "country": "BE"}
        homelab.read_cameras = lambda key, settings, ha: {"cameras": [{"id": key + "/cam", "name": "cam"}],
                                                          "errors": 0, "at": 5}
        self.addCleanup(setattr, homelab, "fetch_external", fetch)
        self.addCleanup(setattr, homelab, "read_cameras", cameras)

        class Monitor:
            def read(self, targets):
                return {(t["host"], t["port"]): [12.0] for t in targets}

        class Nas:
            def read(self, url, key, verify):
                return {"pools": [], "alerts": [], "host": "nas", "version": "25.10"}
        self.start(1)
        self.edge._truenas = Nas()
        self.assertTrue(wait(lambda: len(self.edge.items) == 11))
        for key in ("widget:9", "widget:8", "widget:7", "widget:6", "widget:3", "widget:4"):
            self.editor.setHidden(key, True)
        for widget in (94, 95, 96, 97, 98):
            self.editor.add(widget)
        self.editor.save()
        for item in self.edge._all():
            if item["template"] == "xeneon-ping-monitor":
                self.edge._ping_monitors[item["key"]] = Monitor()
            elif item["template"] == "xeneon-truenas":
                item["settings"].update(url="nas.local", apiKey="k")
            elif item["template"] == "xeneon-cameras":
                item["settings"]["frigateUrl"] = "http://nas:5000"
        self.edge.setActive(True)
        self.assertTrue(wait(lambda: all(self.data(n).get("available") for n in (94, 95, 96, 97))))
        self.assertEqual(self.data(94)["provider"], "Telenet")
        self.assertEqual(self.data(95)["targets"][0]["ms"], 12.0)
        self.assertEqual(self.data(96)["host"], "nas")
        self.assertEqual(self.data(97)["cameras"][0]["name"], "cam")
        self.assertFalse(self.data(98)["available"])

    def test_info_widgets_106_to_108(self):
        # Fakes for the feed, the prices and the radar map; the rain comes from the fake Open-Meteo
        from quartercore import infowidgets as info
        saved = info.fetch_feed, info.fetch_prices, info.fetch_radar
        info.fetch_feed = lambda url, count: {"title": "Feed", "items": [{"title": "Hello", "link": "https://a",
                                                                          "time": 0}]}
        info.fetch_prices = lambda settings: {"prices": [{"name": "Bitcoin", "symbol": "bitcoin", "price": 1,
                                                          "change": 2, "currency": "EUR"}], "at": 1}
        info.fetch_radar = lambda region: b"PNG"
        self.addCleanup(lambda: setattr(info, "fetch_feed", saved[0]) or setattr(info, "fetch_prices", saved[1])
                        or setattr(info, "fetch_radar", saved[2]))
        opened = []
        open_url = e.QDesktopServices.openUrl
        e.QDesktopServices.openUrl = lambda url: opened.append(url.toString())
        self.addCleanup(setattr, e.QDesktopServices, "openUrl", open_url)
        self.start(1)
        self.assertTrue(wait(lambda: len(self.edge.items) == 11))
        for key in ("widget:9", "widget:8", "widget:7", "widget:6"):
            self.editor.setHidden(key, True)
        for widget in (106, 107, 108):
            self.editor.add(widget)
        self.editor.save()
        for item in self.edge._all():
            if item["template"] == "xeneon-rain":
                item["settings"]["radar"] = "NL"
        self.edge.setActive(True)
        self.assertTrue(wait(lambda: all(self.data(n).get("available") for n in (106, 107, 108))))
        self.assertEqual(self.data(106)["items"][0]["title"], "Hello")
        self.assertEqual(self.data(107)["prices"][0]["name"], "Bitcoin")
        self.assertEqual(self.data(108)["summary"], "rainFrom")
        self.assertTrue(wait(lambda: self.data(108)["image"].startswith("radar/")))
        from quartercore import homelabwidgets as homelab
        self.assertEqual(homelab.SNAPSHOTS.get(self.data(108)["image"].split("?")[0]), b"PNG")
        self.edge.openLink("javascript:alert(1)")
        self.edge.openLink("https://a")
        self.assertEqual(opened, ["https://a"])

    def test_around_widgets_109_to_113(self):
        # Fakes for the air, the routes and the timetable; the photos come from a folder made here
        from quartercore import aroundwidgets as around
        saved = around.fetch_air, around.geocode, around.fetch_route, around.find_stop, around.fetch_departures
        around.fetch_air = lambda lat, lon: {"european_aqi": 18, "grass_pollen": 3}
        around.geocode = lambda text, kind=None: (51.0, 3.7, text)
        around.fetch_route = lambda a, b: {"minutes": 42, "km": 55.0}
        around.find_stop = lambda text: ("be:1", "Gent-Sint-Pieters")
        around.fetch_departures = lambda stop, count: [{"line": "T4", "to": "Moscou", "mode": "TRAM",
                                                        "time": time.time() + 300, "delay": 0, "realTime": True,
                                                        "cancelled": False, "track": "", "color": "", "textColor": ""}]

        def restore():
            (around.fetch_air, around.geocode, around.fetch_route, around.find_stop,
             around.fetch_departures) = saved
        self.addCleanup(restore)
        photos = tempfile.TemporaryDirectory()
        self.addCleanup(photos.cleanup)
        Path(photos.name, "one.jpg").write_bytes(b"x")
        self.start(1)
        self.assertTrue(wait(lambda: len(self.edge.items) == 11))
        for key in ("widget:9", "widget:8", "widget:7", "widget:6", "widget:3", "widget:4"):
            self.editor.setHidden(key, True)
        for widget in (109, 110, 111, 112, 113):
            self.editor.add(widget)
        self.editor.save()
        for item in self.edge._all():
            if item["template"] == "xeneon-travel":
                item["settings"]["routes"] = "Work=Home > Office"
            elif item["template"] == "xeneon-departures":
                item["settings"]["stop"] = "Gent"
            elif item["template"] == "xeneon-photos":
                item["settings"]["folder"] = photos.name
        self.edge.setActive(True)
        self.assertTrue(wait(lambda: all(self.data(n).get("available") for n in (109, 110, 111, 112, 113))))
        self.assertEqual(self.data(109)["level"], "good")
        self.assertIn(self.data(110)["moon"]["phase"], around.PHASES)
        self.assertEqual(self.data(111)["routes"][0]["minutes"], 42)
        self.assertEqual(self.data(112)["stop"], "Gent-Sint-Pieters")
        self.assertTrue(self.data(113)["photo"].endswith("one.jpg"))

    def test_daily_and_web_page_114_115(self):
        self.start(1)
        self.assertTrue(wait(lambda: len(self.edge.items) == 11))
        for key in ("widget:9", "widget:8"):
            self.editor.setHidden(key, True)
        for widget in (114, 115):
            self.editor.add(widget)
        self.editor.save()
        for item in self.edge._all():
            if item["template"] == "xeneon-web-page":
                item["settings"]["url"] = "127.0.0.1:1/dashboard"          # never opened: no window here
        self.edge.setActive(True)
        self.assertTrue(wait(lambda: self.data(114).get("available") and self.data(115).get("available")))
        self.assertIn(self.data(114)["kind"], ("quote", "word"))
        self.assertEqual(self.data(115)["url"], "http://127.0.0.1:1/dashboard")

    def test_game_mode(self):
        # Fakes for Do Not Disturb and the power profiles: the test changes nothing on this computer
        class Dnd:
            present, cookie = True, None

            def inhibit(self):
                self.cookie = 7

            def release(self):
                self.cookie = None

        class Profiles:
            active = "balanced"

            def read(self):
                return {"active": self.active, "profiles": ["power-saver", "balanced", "performance"]}

            def set(self, profile):
                self.active = profile
                return True
        self.start(1)
        self.backend.refresh()
        self.backend.refreshDevices()
        self.assertTrue(wait(lambda: len(self.edge.items) == 11 and self.backend.devices and self.backend.connected))
        self.edge._dnd, self.edge._power_profiles = Dnd(), Profiles()
        for key in ("widget:9", "widget:8", "widget:7", "widget:6", "widget:3", "widget:4"):
            self.editor.setHidden(key, True)
        self.editor.add(57)
        self.editor.save()
        item = next(i for i in self.edge._all() if i["template"] == "xeneon-game-mode")
        item["settings"].update(fanProfile="Performance", normalProfile="Normal")
        self.edge.setActive(True)
        self.assertTrue(wait(lambda: self.data(57).get("available") and "fullDevices" in self.edge._raw
                             and self.edge._raw.get("xeneon-power-profile")))
        self.edge.toggleGameMode()
        self.assertTrue(self.data(57)["on"])
        self.assertEqual(self.edge._dnd.cookie, 7)
        self.assertTrue(wait(lambda: self.edge._power_profiles.active == "performance"))
        speeds = lambda profile: [r for r in self.state.requests if r[1] == "/api/speed" and r[2]["profile"] == profile]
        self.assertTrue(wait(lambda: len(speeds("Performance")) == 2))
        self.edge.toggleGameMode()
        self.assertFalse(self.data(57)["on"])
        self.assertIsNone(self.edge._dnd.cookie)
        self.assertTrue(wait(lambda: self.edge._power_profiles.active == "balanced" and len(speeds("Normal")) == 2))

    def test_second_set(self):
        self.start(2)
        self.assertTrue(wait(lambda: {i["key"] for i in self.edge.items} >= {"widget:12", "widget:16"}))
        self.assertNotIn("widget:9", {i["key"] for i in self.edge.items})      # hidden in the fork's layout
        self.assertNotIn("custom:crypto-ticker", {i["key"] for i in self.edge.items})
        self.edge.setActive(True)
        self.assertTrue(wait(lambda: self.data(15).get("available") and self.data(16).get("rows")
                             and self.data(13).get("rows") and self.data(14).get("profiles")))
        self.assertEqual(self.data(16)["temperatures"], [{"name": "Test SSD / hwmon1", "value": "30.0 °C"}])
        self.assertEqual([p["name"] for p in self.data(14)["profiles"]], ["default", "work"])
        self.assertTrue(wait(lambda: self.data(12).get("value") == "41.0", 4000))
        self.edge.changeProfile("KB1", "work")
        self.assertTrue(wait(lambda: [p["active"] for p in self.data(14)["profiles"]] == [False, True], 5000))

    def test_media_buttons(self):
        self.start(1)
        self.edge.media("next")
        self.edge.media("../devices")
        self.assertEqual(self.media.actions, ["next"])

    def test_inactive_polls_nothing(self):
        self.start(1)
        self.edge.setActive(True)
        self.edge.setPreview(True)
        self.edge.setActive(False)
        self.assertTrue(self.edge.tick_timer.isActive())                # the editor preview still runs
        self.edge.setPreview(False)
        self.assertFalse(self.edge.tick_timer.isActive())


class EditorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance() or QCoreApplication([])

    def setUp(self):
        self.server, self.url, self.state = fake_openlinkhub.start()
        self.state.edge = None
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "xeneon-edge.json"
        self.backend = Backend(self.url)
        self.edge = e.Edge(self.backend, sensors=FakeSensors, media=FakeMedia(), energy=TEMP_ENERGY())
        self.messages = []
        self.backend.notify.connect(lambda text, ok: self.messages.append((text, ok)))
        self.editor = EdgeEditor(self.backend, self.edge, path=self.path)
        self.editor.geocoding_url = self.url + "/geocoding"

    def tearDown(self):
        self.server.shutdown()
        self.tmp.cleanup()

    def item(self, key):
        return next(i for i in self.editor.items if i["key"] == key)

    def test_move_resize_and_overlap(self):
        # The clock (0,0 8x4) can't go onto the weather (0,4)
        self.assertFalse(self.editor.place("widget:1", 0, 2, 8, 4))
        self.assertTrue(self.editor.place("widget:1", 0, 0, 6, 3))
        self.assertTrue(self.editor.place("widget:1", 2, 1, 6, 3))
        self.assertFalse(self.editor.place("widget:1", 20, 0, 6, 3))   # outside the grid
        self.assertEqual({k: self.item("widget:1")[k] for k in "xywh"}, {"x": 2, "y": 1, "w": 6, "h": 3})
        self.assertTrue(self.editor.dirty)
        # The kiosk only changes after saving
        clock = next(i for i in self.edge.items if i["widgetId"] == 1)
        self.assertEqual(clock["x"], 0)
        self.editor.save()
        clock = next(i for i in self.edge.items if i["widgetId"] == 1)
        self.assertEqual((clock["x"], clock["w"]), (2, 6))
        self.assertFalse(self.editor.dirty)
        self.assertEqual(json.loads(self.path.read_text())["items"][0]["x"], 2)

    def test_add_hide_remove(self):
        self.assertEqual([(w["id"], w["count"]) for w in self.editor.available][8:11], [(9, 1), (10, 0), (11, 0)])
        # The default layout fills the grid: a new widget comes in hidden
        self.editor.add(13)
        self.assertTrue(self.item("widget:13")["hidden"])
        self.assertFalse(self.messages[-1][1])
        # Hiding the GPU load (12,4 4x8) makes room
        self.editor.setHidden("widget:9", True)
        self.editor.add(15)
        self.assertEqual(self.editor.selected, "widget:15")
        memory = self.item("widget:15")
        self.assertEqual((memory["template"], memory["hidden"]), ("xeneon-memory", False))
        others = [i for i in self.editor.items if i["key"] != "widget:15" and not i["hidden"]]
        self.assertFalse(any(edgelayout.overlaps(memory, o) for o in others))
        self.editor.setHidden("widget:15", True)
        self.editor.save()
        self.assertNotIn("widget:15", {i["key"] for i in self.edge.items})
        self.editor.remove("widget:15")
        self.assertEqual([w["count"] for w in self.editor.available if w["id"] == 15], [0])

    def test_settings_are_checked(self):
        self.editor.setSetting("widget:6", "max", 5000)                   # CPU temperature scale up to 1000
        self.assertNotEqual(self.editor.problem, "")
        self.editor.save()
        self.assertFalse(self.path.exists())
        self.assertFalse(self.messages[-1][1])
        self.editor.setSetting("widget:6", "max", "110")
        self.editor.setSetting("widget:6", "dataColor", "#ff0000")
        self.assertEqual(self.editor.problem, "")
        self.editor.save()
        saved = json.loads(self.path.read_text())
        cpu = next(i for i in saved["items"] if i["widgetId"] == 6)
        self.assertEqual((cpu["settings"]["max"], cpu["settings"]["dataColor"]), (110, "#ff0000"))

    def test_revert_and_defaults(self):
        self.editor.remove("widget:1")
        self.editor.revert()
        self.assertFalse(self.editor.dirty)
        self.editor.place("widget:1", 0, 0, 2, 2)
        self.editor.resetDefaults()
        self.assertEqual(self.item("widget:1")["w"], 8)

    def test_choices(self):
        self.editor.refreshChoices()
        self.assertTrue(wait(lambda: len(self.editor.choices("device", "")) == 2))
        channels = self.editor.choices("channel", "HUB1")
        self.assertEqual([c["value"] for c in channels], [1, 2, 3])
        self.assertTrue(wait(lambda: len(self.editor.choices("battery", "")) == 3))
        names = [f["name"] for f in self.editor.fields("xeneon-weather")]
        self.assertIn("latitude", names)

    def test_city_search(self):
        found = []
        self.editor.citiesFound.connect(found.append)
        self.editor.searchCity("Utrecht")
        self.assertTrue(wait(lambda: found))
        self.assertEqual(found[0][0]["name"], "Utrecht")
        self.editor.setCity("widget:2", found[0][0])
        self.assertEqual(self.item("widget:2")["settings"]["latitude"], 52.09)

    def test_other_program_changed_the_file(self):
        layout = edgelayout.default_layout()
        layout["items"] = layout["items"][:1]
        edgelayout.save(layout, self.path)
        self.editor._watch()
        self.assertEqual([i["widgetId"] for i in self.edge.items], [1])


class XeneonPageTest(unittest.TestCase):
    """The native XENEON EDGE screen page sends the requests of the web page."""

    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance() or QCoreApplication([])

    def setUp(self):
        self.server, self.url, self.state = fake_openlinkhub.start()
        self.backend = Backend(self.url)
        self.backend.selectDevice("EDGE1")
        self.assertTrue(wait(lambda: self.backend.active.get("page") == "xeneon"))

    def tearDown(self):
        self.server.shutdown()

    def test_requests(self):
        b = self.backend
        b.setXeneonValue("brightness", 70)
        b.setXeneonValue("contrast", 40)
        b.setXeneonValue("backlight", 90)
        b.setXeneonTone(1, 200)
        b.setXeneonValue("brightness", 101)                  # not sent
        b.setXeneonValue("volume", 1)                        # not sent
        self.assertTrue(wait(lambda: len(self.state.requests) == 4))
        sent = {path: body for _, path, body in self.state.requests}
        self.assertEqual(sent["/api/brightness/gradual"], {"deviceId": "EDGE1", "brightness": 70})
        self.assertEqual(sent["/api/colortone"], {"deviceId": "EDGE1", "colorTone": 200, "colorToneType": 1})
        self.assertTrue(wait(lambda: (b.active.get("brightness"), b.active.get("backlight"),
                                      b.active.get("tones")) == (70, 90, [150, 200, 140])))
        b.resetXeneon()
        self.assertTrue(wait(lambda: b.active.get("brightness") == 50 and b.active.get("tones")[1] == 126))


class EditorMouseTest(unittest.TestCase):
    def test_drag_and_resize_in_the_preview(self):
        """The QML side: the page scrolls, so the drag must not be taken over."""
        import subprocess
        script = Path(__file__).resolve().parent / "qml_drag_check.py"
        out = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, timeout=60)
        line = [l for l in out.stdout.splitlines() if l.startswith("{")]
        self.assertTrue(line, out.stderr[-2000:])
        result = json.loads(line[-1])
        self.assertEqual(result["selected"], "widget:1")
        self.assertEqual(result["resized"], {"x": 0, "y": 0, "w": 6, "h": 3})
        self.assertEqual(result["moved"], {"x": 2, "y": 0, "w": 6, "h": 3})
        self.assertTrue(result["dirty"])


class KioskWindowTest(unittest.TestCase):
    def test_the_kiosk_window_stays(self):
        """The kiosk closed a second after opening the layout editor: QML deleted the window."""
        import subprocess
        script = Path(__file__).resolve().parent / "window_check.py"
        out = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, timeout=60)
        line = [l for l in out.stdout.splitlines() if l.startswith("{")]
        self.assertTrue(line, out.stderr[-2000:])
        self.assertEqual(json.loads(line[-1]), {"made": True, "alive": True, "kept": 1})


class LayoutSectionTest(unittest.TestCase):
    def test_the_layout_page_stays_while_the_device_refreshes(self):
        """The layout page jumped back to the open device after its first refresh."""
        import subprocess
        script = Path(__file__).resolve().parent / "section_check.py"
        out = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, timeout=60)
        line = [l for l in out.stdout.splitlines() if l.startswith("{")]
        self.assertTrue(line, out.stderr[-2000:])
        self.assertEqual(json.loads(line[-1]), {"after": "edge", "opened": ""})


if __name__ == "__main__":
    unittest.main()
