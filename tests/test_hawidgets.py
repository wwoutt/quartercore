# Tests for hawidgets.py: energy, thermostat, rooms, scenes and presence from Home Assistant states
# Author: wwoutt (2026-12-24), written by Claude (Anthropic)
# License: GPL-3.0 or later

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quartercore import hawidgets as w  # noqa: E402

STATES = {
    "sensor.solar": {"entity_id": "sensor.solar", "state": "2.4", "attributes": {"unit_of_measurement": "kW"}},
    "sensor.grid": {"entity_id": "sensor.grid", "state": "-900", "attributes": {"unit_of_measurement": "W"}},
    "sensor.solar_today": {"entity_id": "sensor.solar_today", "state": "10", "attributes": {"unit_of_measurement": "kWh"}},
    "sensor.export_today": {"entity_id": "sensor.export_today", "state": "4000",
                            "attributes": {"unit_of_measurement": "Wh"}},
    "climate.living": {"entity_id": "climate.living", "state": "heat", "attributes": {
        "friendly_name": "Living", "current_temperature": 19.5, "temperature": 21, "hvac_action": "heating",
        "hvac_modes": ["off", "heat", "auto", "weird"], "min_temp": 7, "max_temp": 30}},
    "light.a": {"entity_id": "light.a", "state": "on", "attributes": {"brightness": 255}},
    "light.b": {"entity_id": "light.b", "state": "off", "attributes": {}},
    "light.c": {"entity_id": "light.c", "state": "unavailable", "attributes": {}},
    "scene.movie": {"entity_id": "scene.movie", "state": "2026-12-24T08:58:00+00:00",
                    "attributes": {"friendly_name": "Movie"}},
    "scene.dinner": {"entity_id": "scene.dinner", "state": "2026-12-01T08:00:00+00:00", "attributes": {}},
    "person.sam": {"entity_id": "person.sam", "state": "home", "last_changed": "2026-12-24T07:00:00+00:00",
                   "attributes": {"friendly_name": "Sam", "entity_picture": "/api/image/serve/abc/512x512"}},
    "person.alex": {"entity_id": "person.alex", "state": "work", "attributes": {"friendly_name": "Alex",
                                                                              "entity_picture": "https://evil/x.jpg"}},
}
NOW = 1798102800.0          # 2026-12-24 09:00 UTC


class EnergyTest(unittest.TestCase):
    def test_flow(self):
        view = w.energy_view({"solarPower": "sensor.solar", "gridPower": "sensor.grid", "solarToday": "sensor.solar_today",
                              "exportToday": "sensor.export_today"}, STATES.get, True)
        self.assertEqual((view["solar"], view["grid"], view["home"]), (2400.0, -900.0, 1500.0))
        self.assertTrue(view["exporting"])
        self.assertEqual(view["selfUse"], 0.6)
        inverted = w.energy_view({"gridPower": "sensor.grid", "invertGrid": True}, STATES.get, True)
        self.assertTrue(inverted["importing"])
        self.assertEqual(w.energy_view({}, STATES.get, True)["reason"], "notSet")
        self.assertEqual(w.energy_view({"solarPower": "x"}, STATES.get, False)["reason"], "noHomeAssistant")


class ThermostatTest(unittest.TestCase):
    def test_view_and_clamp(self):
        view = w.thermostat_view({"climateEntity": "climate.living"}, STATES.get, True)
        self.assertEqual((view["current"], view["target"], view["step"], view["modes"]),
                         (19.5, 21, 0.5, ["off", "heat", "auto"]))
        self.assertEqual(w.clamp_target(21.26, 7, 30, 0.5), 21.5)
        self.assertEqual(w.clamp_target(40, 7, 30, 0.5), 30)
        self.assertEqual(w.thermostat_view({"climateEntity": "light.a"}, STATES.get, True)["reason"], "notSet")
        self.assertEqual(w.thermostat_view({"climateEntity": "climate.gone"}, STATES.get, True)["reason"],
                         "unavailable")


class RoomsTest(unittest.TestCase):
    def test_rooms(self):
        rooms = w.parse_rooms('[{"name": "Living", "lights": ["light.a", "light.b", "light.c", "bad"]},'
                              ' {"name": "Attic", "lights": ["light.c"]}]')
        view = w.rooms_view({}, rooms, STATES.get, True)
        self.assertEqual([(r["name"], r["on"], r["count"], r["brightness"]) for r in view["rooms"]],
                         [("Living", 1, 2, 1.0)])                     # unavailable lights and the empty attic out
        self.assertEqual(w.rooms_view({"rooms": "Kitchen"}, rooms, STATES.get, True)["reason"], "noRooms")
        self.assertEqual(w.rooms_view({}, None, STATES.get, True)["reason"], "loading")
        self.assertIsNone(w.parse_rooms("oops"))
        self.assertIn("area_entities", w.ROOMS_TEMPLATE)


class ScenesTest(unittest.TestCase):
    def test_scenes(self):
        view = w.scenes_view({}, STATES, True, now=NOW)
        self.assertEqual([(s["name"], s["recent"]) for s in view["scenes"]], [("dinner", False),
                                                                             ("Movie", True)])
        chosen = w.scenes_view({"scenes": "scene.movie, light.a"}, STATES, True, now=NOW)
        self.assertEqual([s["entity"] for s in chosen["scenes"]], ["scene.movie"])
        self.assertEqual(w.scenes_view({}, {}, True)["reason"], "noScenes")


class PresenceTest(unittest.TestCase):
    def test_people(self):
        view = w.presence_view({}, STATES, True, {"person.sam": "presence/person.sam"})
        self.assertEqual([(p["name"], p["home"], p["where"], p["picture"]) for p in view["people"]],
                         [("Sam", True, "", "presence/person.sam"), ("Alex", False, "work", "")])
        self.assertEqual(view["home"], 1)
        self.assertEqual(w.picture_path(STATES["person.sam"]), "/api/image/serve/abc/512x512")
        self.assertEqual(w.picture_path(STATES["person.alex"]), "")           # never fetched from another host
        self.assertEqual(w.presence_view({}, {}, True, {})["reason"], "noPeople")



class AppliancesTest(unittest.TestCase):
    def test_kinds(self):
        states = {
            "sensor.washer_left": {"state": "72", "attributes": {"unit_of_measurement": "min",
                                                                 "friendly_name": "Washer"}},
            "sensor.dishwasher_end": {"state": "2026-12-24T09:30:00+00:00", "attributes": {"device_class": "timestamp"}},
            "sensor.dryer": {"state": "finished", "attributes": {}},
            "sensor.oven": {"state": "Running", "attributes": {}},
            "sensor.done_end": {"state": "2026-12-24T08:00:00+00:00", "attributes": {}},
        }
        view = w.appliances_view({"appliances": ",".join(states) + ", sensor.gone"}, states, True, now=NOW)
        self.assertEqual([(a["running"], a["done"], a["minutesLeft"]) for a in view["appliances"]],
                         [(True, False, 72), (True, False, 30), (False, True, None), (True, False, None),
                          (False, True, 0)])
        self.assertEqual(view["appliances"][0]["endsAt"], NOW + 72 * 60)
        self.assertEqual(view["running"], 3)
        self.assertEqual(w.appliances_view({}, states, True)["reason"], "notSet")


class ParcelsTest(unittest.TestCase):
    def test_parcels(self):
        states = {
            "sensor.17track": {"state": "2", "attributes": {"packages": [
                {"friendly_name": "Shoes", "info_text": "In transit", "tracking_number": "X1"},
                {"tracking_number": "X2", "status": "Out for delivery"}, "junk"]}},
            "sensor.postnl_delivery": {"state": "1", "attributes": {"friendly_name": "PostNL"}},
            "sensor.dhl_none": {"state": "0", "attributes": {}},
        }
        view = w.parcels_view({"parcelEntities": " ".join(states)}, states, True)
        self.assertEqual([(p["name"], p["status"]) for p in view["parcels"]],
                         [("Shoes", "In transit"), ("X2", "Out for delivery"), ("PostNL", "")])
        self.assertEqual(view["count"], 3)
        self.assertEqual(w.parcels_view({"parcelEntities": "sensor.gone"}, states, True)["reason"], "unavailable")


if __name__ == "__main__":
    unittest.main()
