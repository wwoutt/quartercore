# Tests for the controller page; the requests are recorded, nothing is sent
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QCoreApplication, QObject, Signal  # noqa: E402

from fake_openlinkhub import initial_controller  # noqa: E402
from quartercore.backend import page_kind  # noqa: E402
from quartercore.controller import Controller, controller_view  # noqa: E402
from quartercore.keyboard import key_list  # noqa: E402


class ControllerViewTest(unittest.TestCase):
    def test_view(self):
        device = initial_controller()
        self.assertEqual(page_kind(device), "controller")
        v = controller_view(device)
        self.assertEqual((v["battery"], v["brightness"], v["vibration"], v["sleepMode"]), (71, 80, [100, 60], 15))
        self.assertEqual(v["zones"], [{"id": "0", "name": "Controller", "color": "#00ffff"}])
        self.assertEqual(v["sticks"][1], {"id": 1, "mode": 1, "x": 20, "y": 25, "invert": True})
        self.assertEqual([(a["name"], a["min"]) for a in v["analog"]],
                         [("Left thumbstick", 5), ("Right thumbstick", 5), ("Left trigger", 2), ("Right trigger", 2)])
        self.assertEqual(v["analog"][0]["points"][2], {"x": 40, "y": 40})
        self.assertEqual([b["keyId"] for b in v["buttons"]], [2, 2048, 4096, 268435456, 2147483648])

    def test_no_sleep_on_the_cable(self):
        self.assertEqual(len(controller_view(initial_controller())["sleepModes"]), 3)
        self.assertEqual(controller_view(initial_controller(usb=True))["sleepModes"], [])

    def test_sparse_device_data(self):
        v = controller_view({"Template": "scufenvisionproW.html", "DeviceProfile": None, "Connected": False})
        self.assertEqual((v["connected"], v["analog"], v["buttons"], v["zones"]), (False, [], [], []))


class FakeApi:
    def __init__(self):
        self.asked = []

    def get(self, path, done):
        self.asked.append(path)
        if path == "/api/input/controller":
            done(True, {"data": {"134": {"Name": "(Controller) L2", "CommandCode": 312}}}, None)


class FakeBackend(QObject):
    activeChanged = Signal()
    notify = Signal(str, bool)

    def __init__(self):
        super().__init__()
        self.api = FakeApi()
        self.sent = []
        self.active = dict(controller_view(initial_controller()), page="controller")

    def _change(self, path, body, method="post"):
        assert body.pop("deviceId") == "SC1"
        self.sent.append((path, body))


class ControllerTest(unittest.TestCase):
    def setUp(self):
        self.qt = QCoreApplication.instance() or QCoreApplication([])
        self.backend = FakeBackend()
        self.controller = Controller(self.backend)
        self.backend.activeChanged.emit()
        self.sent = self.backend.sent

    def test_light_sleep_and_vibration(self):
        self.controller.setZoneColors({"0": "#010203"})
        self.controller.setSleep(60)
        self.controller.setVibration(1, 140)
        self.controller.setVibration(2, 50)                 # there is no third motor
        self.assertEqual(self.sent, [
            ("/api/controller/zoneColors", {"colorZones": {"0": {"red": 1, "green": 2, "blue": 3}}}),
            ("/api/controller/sleep", {"sleepMode": 60}),
            ("/api/controller/vibration", {"vibrationModule": 1, "vibrationValue": 100})])

    def test_a_stick_goes_as_a_whole(self):
        self.controller.setStick(1, {"x": 90})
        self.controller.setStick(5, {"x": 10})
        self.assertEqual(self.sent, [("/api/controller/emulation", {
            "emulationDevice": 1, "emulationMode": 1, "sensitivityX": 50, "sensitivityY": 25, "invertYAxis": True})])

    def test_the_number_of_points_stays(self):
        points = [{"x": i * 20, "y": i * 20} for i in range(6)]
        self.controller.setAnalog(2, points[:5], 2, 2)      # OpenLinkHub would keep the old last point
        self.controller.setAnalog(9, points, 2, 2)
        self.assertEqual(self.sent, [])
        self.controller.setAnalog(2, points, 0, 99)
        (path, body), = self.sent
        self.assertEqual((path, body["analogDevice"], body["deadZoneMin"], body["deadZoneMax"], body["curveData"]),
                         ("/api/controller/setGraph", 2, 2, 15, points))

    def test_buttons(self):
        self.assertEqual(self.controller.buttonValues["4"], [{"value": 134, "name": "(Controller) L2", "code": 312}])
        self.controller.setButton(2048, {"type": 4, "value": 134})
        path, body = self.sent[0]
        self.assertEqual((path, body["keyIndex"], body["keyAssignmentType"], body["keyAssignmentValue"]),
                         ("/api/controller/updateKeyAssignment", 2048, 4, 134))

    def test_no_list_in_an_old_openlinkhub(self):
        self.assertEqual((key_list("not found"), key_list(None)), ([], []))


class ControllerPageTest(unittest.TestCase):
    def test_the_page(self):
        """With the mouse: drag a curve point, pick a preset, save; and the button number past a Qt int."""
        out = subprocess.run([sys.executable, str(HERE / "controller_check.py")], capture_output=True, text=True, timeout=60)
        lines = [line for line in out.stdout.splitlines() if line.startswith("{")]
        self.assertTrue(lines, out.stderr[-2000:])
        result = json.loads(lines[-1])
        self.assertEqual(result["dragged"], [0, 60, 40, 60, 80, 100])       # only the second point, only up
        self.assertEqual(result["end"], [0, 60, 40, 60, 80, 100])           # the last point can't move
        self.assertEqual(result["kept"], [0, 60, 40, 60, 80, 100])          # a reload keeps unsaved edits
        self.assertEqual(result["sent"][0]["curveData"][1], {"x": 20, "y": 60})
        self.assertEqual(result["sent"][1]["keyIndex"], 2147483648)
        self.assertEqual(result["otherProfile"], [0, 20, 40, 60, 80, 100])
        self.assertEqual(result["warnings"], [])


if __name__ == "__main__":
    unittest.main()
