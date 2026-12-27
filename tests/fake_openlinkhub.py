# A small fake OpenLinkHub for tests and screenshots, never touches hardware
# Author: wwoutt (2026-11-10), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Standalone: python3 tests/fake_openlinkhub.py [port]   (default 27099)
# then: python3 -m quartercore --url http://127.0.0.1:27099

import copy
import json
import time
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CPU_CURVE = [{"x": 0, "y": 30}, {"x": 50, "y": 40}, {"x": 80, "y": 80}, {"x": 200, "y": 100}]
PUMP_CURVE = [{"x": 0, "y": 60}, {"x": 70, "y": 70}, {"x": 200, "y": 100}]


def initial_profiles():
    def profile(sensor, sensor_name, steps=None, linear=False, zero_rpm=False, hidden=False):
        return {"sensor": sensor, "sensorString": sensor_name, "linear": linear, "zeroRpm": zero_rpm,
                "Hidden": hidden, "profiles": steps or [{"id": 1, "min": 0, "max": 30}, {"id": 2, "min": 30, "max": 200}],
                "points": {"0": copy.deepcopy(PUMP_CURVE), "1": copy.deepcopy(CPU_CURVE)}}
    return {
        "Normal": profile(0, "CPU"),
        "Quiet": profile(0, "CPU"),
        "Performance": profile(0, "CPU"),
        "Gaming": profile(1, "GPU", zero_rpm=True),
        "Liquid": profile(2, "Liquid Temperature", linear=True),
        "Fixed": profile(0, "CPU", steps=[{"id": 1, "min": 0, "max": 200, "fans": 70, "pump": 70}]),
        "aioCriticalTemperature": profile(2, "Liquid Temperature", hidden=True),
    }


def rgb(r, g, b, temperature=0, position=0):
    return {"red": r, "green": g, "blue": b, "brightness": 1, "position": position, "temperature": temperature, "Hex": ""}


def effect(name, speed=4, start=(0, 255, 255), end=(0, 255, 255), direction=0, gradients=None, middle=(0, 0, 0)):
    return {"speed": speed, "brightness": 1, "smoothness": 20, "start": rgb(*start), "middle": rgb(*middle),
            "end": rgb(*end), "gradients": gradients, "minTemp": 0, "maxTemp": 0, "profileName": name,
            "alternateColors": False, "rgbDirection": direction, "perLed": False}


def initial_effects():
    return {
        "static": effect("Static", start=(0, 255, 255), end=(0, 255, 255)),
        "colorwave": effect("Color Wave", speed=2, start=(255, 0, 0), end=(0, 0, 255), direction=4),
        "rainbow": effect("Rainbow", speed=4),
        "cpu-temperature": dict(effect("CPU Temperature"), start=rgb(0, 255, 0, 20), middle=rgb(255, 255, 0, 50),
                                end=rgb(255, 0, 0, 95)),
        "gradient": effect("Gradient", speed=10, gradients={
            "0": rgb(255, 0, 0, position=0), "1": rgb(0, 255, 0, position=0.5), "2": rgb(0, 0, 255, position=1)}),
        "probe-temperature": effect("Probe Temperature"),
        "off": effect(""),
        "keyboard": effect("Keyboard"),
        "led": dict(effect("Per LED"), perLed=True),
    }


HUB = {
    "serial": "HUB1", "product": "iCUE LINK System Hub", "firmware": "1.0", "Template": "lsh.html",
    "DeviceProfile": {"BrightnessSlider": 100}, "RGBModes": ["static", "rainbow"],
    "devices": {
        "1": {"name": "iCUE LINK RX RGB", "label": "Set Label", "description": "Fan", "rpm": 700,
              "temperatureString": "", "profile": "Normal", "rgb": "static", "HasSpeed": True},
        "2": {"name": "iCUE LINK TITAN 360", "label": "Set Label", "description": "AIO", "rpm": 2400,
              "temperatureString": "26.5 °C", "profile": "Normal", "rgb": "static", "HasSpeed": True},
        "3": {"name": "Temperature probe", "label": "Set Label", "description": "Probe", "rpm": 0,
              "temperatureString": "30 °C", "profile": "", "rgb": "", "HasSpeed": False, "IsTemperatureProbe": True},
    },
}


def psu_channel(channel, name, **values):
    base = {"channelId": channel, "name": name, "label": name, "rpm": 0, "volts": 0, "amps": 0, "watts": 0,
            "temperatureString": "", "HasSpeed": False, "HasTemps": False, "HasWatts": False, "HasVolts": False,
            "MainPSU": False}
    base.update(values)
    return base


PSU = {
    "serial": "PSU1", "product": "HX1500i", "Template": "psuhid.html", "InputVoltage": 230,
    "DeviceProfile": {"FanMode": 0},
    "FanModes": {"0": "Default", "4": "40 %", "10": "100 %"},
    "devices": {
        "0": psu_channel(0, "HX1500i", watts=110, HasWatts=True, MainPSU=True),
        "1": psu_channel(1, "Fan 1", rpm=0, HasSpeed=True),
        "2": psu_channel(2, "PSU Temperature", temperatureString="40.2 °C", HasTemps=True),
        "4": psu_channel(4, "Power Out", watts=92, HasWatts=True),
        "5": psu_channel(5, "12V Rail", volts=12.15, amps=7.25, watts=82, HasWatts=True, HasVolts=True),
        "6": psu_channel(6, "5V Rail", volts=5.09, amps=2, watts=10, HasWatts=True, HasVolts=True),
    },
}


def key(name, width=65, left=15, top=15, height=70, css="", color=(0, 255, 0), **flags):
    return dict({"keyName": name, "width": width, "height": height, "left": left, "top": top, "css": css,
                 "color": rgb(*color), "onlyColor": False, "noColor": False,
                 # Key assignment: "default" means the key does its normal job
                 "default": True, "actionType": 0, "actionCommand": 0, "actionHold": False,
                 "toggleDelay": 0, "modifierKey": 0, "retainOriginal": False, "deviceId": "",
                 "modifier": False}, **flags)


# /api/input/...: index -> name and Linux key code; the fake uses its own indexes
INPUT_KEYS = {"0": {"Name": "None", "CommandCode": 0}, "101": {"Name": "A", "CommandCode": 30},
              "102": {"Name": "B", "CommandCode": 48}, "103": {"Name": "H", "CommandCode": 35},
              "104": {"Name": "Left Ctrl", "CommandCode": 29}}
MEDIA_KEYS = {"1": {"Name": "Volume Up", "CommandCode": 115}, "2": {"Name": "Volume Down", "CommandCode": 114}}
MOUSE_BUTTONS = {"201": {"Name": "Left Button", "CommandCode": 272}, "202": {"Name": "Right Button", "CommandCode": 273}}
ASSIGNMENT_TYPES = {"0": "None", "1": "Media Keys", "2": "DPI +", "3": "Keyboard", "4": "DPI -", "8": "Sniper",
                    "9": "Mouse", "10": "Macro", "13": "Scroll Up", "21": "Change Profile"}
DIAL_OPTIONS = {1: "Volume Control", 2: "Brightness"}


def initial_macros():
    return {"1": {"id": 1, "name": "Hello", "repeat": 0, "repeatDelay": 0, "actions": {
        "0": {"actionType": 3, "actionCommand": 103, "actionDelay": 0, "actionHold": False, "actionRepeat": 0,
              "actionRepeatDelay": 0, "actionText": "", "mousePositionX": 0, "mousePositionY": 0,
              "mousePositionAbsolute": False},
        "1": {"actionType": 5, "actionCommand": 0, "actionDelay": 50, "actionHold": False, "actionRepeat": 0,
              "actionRepeatDelay": 0, "actionText": "", "mousePositionX": 0, "mousePositionY": 0,
              "mousePositionAbsolute": False}}}}


def initial_keyboard():
    led = dict(width=10, height=40, left=0, top=0, onlyColor=True)
    keys = {
        "0": {"keys": {"1": key("", width=80, left=0, top=0, height=20, css="keyboard-key wide100", onlyColor=True),
                       "2": key("", width=80, left=10, top=0, height=20, css="keyboard-key wide100", onlyColor=True)}},
        "1": {"keys": {"3": key("", css="keyboard-key left-led-1", **led),
                       "4": key("ESC"), "5": key("F1", left=95), "6": key("WH +", noColor=True),
                       "7": key("", css="keyboard-key right-led-1", **led)}},
        "2": {"keys": {"8": key("", css="keyboard-key left-led-2", **led),
                       "9": key("Tab", width=108),
                       "10": key("Q", color=(255, 0, 0), default=False, actionType=3, actionCommand=101),
                       "11": key("+", height=155),
                       "12": key("", css="keyboard-key right-led-2", **led)}},
    }
    return {
        "serial": "KB1", "product": "K100", "firmware": "1.15", "Template": "k100.html",
        "userProfiles": {"default": {"Active": True}, "work": {"Active": False}},
        "DeviceProfile": {"Profile": "default", "Profiles": ["default", "Gaming"], "RGBProfile": "static",
                          "Layout": "US", "PollingRate": 4, "ControlDial": 1, "DebounceTime": 1,
                          "DisableWinKey": False, "DisableShiftTab": False, "DisableAltTab": True,
                          "DisableAltF4": False,
                          "ControlDialColors": {"1": rgb(255, 255, 255), "2": rgb(0, 255, 255)},
                          "Keyboards": {"default": {"row": keys}, "Gaming": {"row": copy.deepcopy(keys)}}},
        "RGBModes": ["keyboard", "rainbow", "static"], "Layouts": ["US", "DE"],
        "PollingRates": {"0": "Not Set", "4": "1000 Hz / 1 msec", "7": "8000 Hz / 0.125 msec"},
        "ControlDialOptions": {"1": "Volume Control", "2": "Brightness"},
        "DebounceTimes": {"1": "1ms", "2": "2ms"},
    }


def initial_headset():
    bands = ["32", "64", "125", "250", "500", "1K", "2K", "4K", "8K", "16K"]
    return {
        "serial": "HS1", "product": "HS80 MAX WIRELESS", "firmware": "n/a", "Template": "hs80maxW.html",
        "Connected": True, "BatteryLevel": 80,
        "userProfiles": {"default": {"Active": True}, "music": {"Active": False}},
        "profileOrder": ["music", "default"],
        "DeviceProfile": {
            "RGBProfile": "headset", "BrightnessSlider": 100, "SleepMode": 15, "DisableMicIndicator": 1,
            "SideTone": 0, "SideToneValue": 0,
            "ZoneColors": {"0": {"Color": rgb(68, 255, 0), "Name": "Logo"},
                           "1": {"Color": rgb(19, 0, 255), "Name": "Mic"}},
            "Equalizers": {str(i + 1): {"Name": name, "Value": 0} for i, name in enumerate(bands)},
        },
        "RGBModes": ["headset", "off", "rainbow", "static"],
        "SleepModes": {"0": "Off", "1": "1 minute", "15": "15 minutes", "60": "1 hour"},
        "MuteIndicators": {"0": "Disabled", "1": "Enabled"}, "SideToneModes": {"0": "Disabled", "1": "Enabled"},
        "KeyAssignment": {"1": {"name": "Scroll Press", "default": True, "actionType": 0, "actionCommand": 0,
                                "actionHold": False, "onRelease": False}},
        "KeyAssignmentTypes": {"0": "None", "1": "Media Keys", "10": "Macro", "11": "Profile Switch",
                               "3": "Keyboard", "9": "Mouse"},
    }


def initial_mouse(template="m75W.html", usb=False, **profile):
    """A mouse with the fields most upstream drivers have; "template" decides what the page shows."""
    colors = [(255, 0, 0), (255, 165, 0), (0, 255, 0), (0, 0, 255), (255, 255, 255)]
    names = {0: "None", 1: "Media Keys", 2: "DPI", 3: "Keyboard", 8: "Sniper", 9: "Mouse", 10: "Macro",
             11: "Profile Switch", 23: "Global Profile"}
    def button(name, **fields):
        return dict({"name": name, "default": True, "actionType": 0, "actionCommand": 0, "actionHold": False,
                     "onRelease": False, "deviceId": ""}, **fields)
    return {
        "serial": "MS1", "product": "M75 WIRELESS", "firmware": "5.7.71", "Template": template,
        "Connected": True, "Usb": usb, "BatteryLevel": 64, "MinDPI": 100, "MaxDPI": 26000,
        "userProfiles": {"default": {"Active": True}}, "profileOrder": ["default"],
        "DeviceProfile": dict({
            "RGBProfile": "mouse", "BrightnessSlider": 100, "PollingRate": 4, "SleepMode": 15, "LiftHeight": 2,
            "AngleSnapping": 0, "ButtonOptimization": 1, "LeftHandMode": 0, "RGBCluster": False,
            "OpenRGBIntegration": False, "SurfaceSelection": 0, "MultiGesture": 0,
            "DPIColor": rgb(0, 255, 255), "SniperColor": rgb(255, 0, 255),
            "ZoneColors": {"0": {"Name": "Bottom", "Color": rgb(255, 0, 0)}, "1": {"Name": "Logo", "Color": rgb(255, 255, 0)}},
            "Profiles": {str(i): {"name": "Stage %d" % (i + 1), "Value": v, "Color": rgb(*colors[i]), "Sniper": False}
                         for i, v in enumerate((400, 800, 1200, 1600, 3200))},
            "Tilts": {str(i): {"Name": n + " Tilt", "Value": 20} for i, n in enumerate(("Left", "Right", "Forward", "Back"))},
        }, **profile),
        "RGBModes": ["mouse", "off", "rainbow", "static"],
        "PollingRates": {"0": "Not Set", "1": "125 Hz / 8 msec", "4": "1000 Hz / 1 msec"},
        "SleepModes": {"1": "1 minute", "15": "15 minutes", "60": "1 hour"},
        "LiftHeights": {"2": "Low", "3": "Medium", "4": "High"},
        "SurfaceSelections": {"0": "Default", "1": "MM Glass"},
        "KeyAssignment": {"1": button("Left Click"), "2": button("Right Click"), "4": button("Middle Click"),
                          "8": button("Forward", default=False, actionType=23, deviceId="game1")},
        "KeyAssignmentTypes": {str(k): v for k, v in names.items()},
    }


def initial_controller(usb=False, **profile):
    """A SCUF ENVISION PRO with the start values of upstream scufenvisionproWU.go."""
    def button(name, **fields):
        return dict({"name": name, "default": True, "actionType": 0, "actionCommand": 0, "actionHold": False,
                     "onRelease": False, "deviceId": ""}, **fields)
    def analog(dead_zone):
        return {"DeadZoneMin": dead_zone, "DeadZoneMax": dead_zone,
                "points": {str(i): {"x": i * 20, "y": i * 20} for i in range(6)}}
    return {
        "serial": "SC1", "product": "SCUF ENVISION PRO", "firmware": "1.4.20", "Template": "scufenvisionproW.html",
        "Connected": True, "Usb": usb, "BatteryLevel": 71,
        "userProfiles": {"default": {"Active": True}}, "profileOrder": None,
        "DeviceProfile": dict({
            "RGBProfile": "controller", "BrightnessSlider": 80, "SleepMode": 15,
            "ZoneColors": {"0": {"Name": "Controller", "Color": rgb(0, 255, 255)}},
            "LeftVibrationValue": 100, "RightVibrationValue": 60,
            "LeftThumbStickMode": 0, "LeftThumbStickSensitivityX": 5, "LeftThumbStickSensitivityY": 5,
            "LeftThumbStickInvertY": False,
            "RightThumbStickMode": 1, "RightThumbStickSensitivityX": 20, "RightThumbStickSensitivityY": 25,
            "RightThumbStickInvertY": True,
            "AnalogData": {"0": analog(5), "1": analog(5), "2": analog(2), "3": analog(2)},
        }, **profile),
        "RGBModes": ["controller", "off", "rainbow", "static"],
        "SleepModes": {"0": "Never", "15": "15 minutes", "60": "1 hour"},
        "ThumbStickModes": {"0": "None", "1": "Mouse", "2": "Thumbstick"},
        "KeyAssignment": {"1": button("A"), "2": button("B"), "2048": button("L2"), "4096": button("R2"),
                          "268435456": button("G3", default=False, actionType=1, actionCommand=1, actionHold=True),
                          "2147483648": button("Profile")},
        "KeyAssignmentTypes": {"0": "None", "1": "Media Keys", "2": "DPI", "3": "Keyboard", "4": "Controller",
                               "8": "Sniper", "9": "Mouse", "10": "Macro"},
    }


def initial_cooler(template="ccxt.html", **profile):
    """A Commander hub or cooler, with the fields and start values of its upstream driver."""
    def part(channel, name, **fields):
        return dict({"channelId": channel, "deviceId": "Fan-%d" % channel, "name": name, "rpm": 0, "temperature": 0,
                     "temperatureString": "", "description": "Fan", "profile": "", "rgb": "", "label": "Set Label",
                     "HasSpeed": False, "HasTemps": False, "IsTemperatureProbe": False}, **fields)

    def fan(channel, **fields):
        return part(channel, **dict({"name": "Fan %d" % (channel + 1), "rpm": 900, "profile": "Normal", "HasSpeed": True}, **fields))

    def probe(channel):
        return part(channel, "Temperature Probe 0", description="Probe", temperature=31, temperatureString="31.0 °C",
                    HasTemps=True, IsTemperatureProbe=True)

    def light(channel, name="QL RGB Series Fan", **fields):
        return part(channel, name, description="LED", rgb="static", **fields)

    def own(*channels):
        return {str(c): {"0": {"Enabled": False, "RGBStartColor": rgb(0, 255, 255), "RGBMiddleColor": rgb(0, 0, 0),
                               "RGBEndColor": rgb(255, 0, 0), "RgbModeSpeed": 3}} for c in channels}
    led_types = [{"Index": 0, "Name": "No Device", "Total": 0}, {"Index": 1, "Name": "HD RGB Series Fan", "Total": 12},
                 {"Index": 5, "Name": "QL RGB Series Fan", "Total": 34}]
    amounts = {str(i): "%d Devices" % i for i in range(7)}
    pump = {"description": "Pump", "rpm": 2400, "temperatureString": "33.5 °C", "HasTemps": True}
    fixed = {"0": "Quiet", "1": "Normal", "2": "Performance"}
    device = {
        "serial": "CO1", "firmware": "2.10.219", "Template": template,
        "userProfiles": {"default": {"Active": True}, "game": {"Active": False}},
        "RGBModes": ["cpu-temperature", "off", "rainbow", "static"],
    }
    values = {"BrightnessSlider": 90, "RGBCluster": False, "OpenRGBIntegration": False}
    if template in ("cc.html", "ccxt.html", "cduo.html"):
        device.update(product={"cc.html": "Commander Core", "ccxt.html": "Commander Core XT"}.get(template, "Commander DUO"),
                      devices={"0": fan(0), "1": fan(1, label="Front"), "6": probe(6)},
                      rgbDevices={"0": light(0), "1": light(1, label="Top")})
        values["RGBOverride"] = own(0, 1)
    if template == "cc.html":
        device["devices"]["0"].update(pump, name="H150i ELITE CAPELLIX", description="AIO")
        device.update(HasLCD=True, LCDModes={"0": "Liquid Temperature", "2": "CPU Temperature", "10": "Image / GIF"},
                      LCDRotations={"0": "default", "1": "90 degrees"}, LCDBrightnessLevels={"1": "Off", "64": "100 %"})
        values.update(LCDMode=2, LCDRotation=0, LCDBrightness=64)
    if template == "ccxt.html":
        device.update(ExternalLedDevice=led_types, ExternalLedDeviceAmount=amounts, IsCase=False,
                      FreeLedPorts={"2": "RGB Port 3", "3": "RGB Port 4"})
        values.update(ExternalHubDeviceType=5, ExternalHubDeviceAmount=3, CustomLEDs={"2": 1})
    if template in ("ccxt.html", "cduo.html"):
        for item in device["rgbDevices"].values():
            item.update(probeId=0, minTemp=0, maxTemp=60)
    if template == "cduo.html":
        values["CommanderDuoOverride"] = {"0": {"Enabled": False, "LedChannels": 20}, "1": {"Enabled": False, "LedChannels": 0}}
    if template == "cpro.html":
        device.update(product="Commander PRO", devices={"0": fan(0), "6": probe(6), "10": light(10, "HD RGB Series Fan")},
                      ExternalLedDevice=led_types[1:], ExternalLedDeviceAmount=amounts,
                      RailVoltages={"0": {"Name": "12V", "Value": 12.08}, "1": {"Name": "5V", "Value": 5.02}})
        values["ExternalHubs"] = {"0": {"PortId": 0, "ExternalHubDeviceType": 1, "ExternalHubDeviceAmount": 1},
                                  "1": {"PortId": 1, "ExternalHubDeviceType": 0, "ExternalHubDeviceAmount": 0}}
    if template in ("elite.html", "platinum.html", "hydro.html", "cone.html"):
        device.update(product={"elite.html": "iCUE H100i RGB PRO XT", "platinum.html": "H100i PLATINUM",
                               "hydro.html": "H100i V2"}.get(template, "CORSAIR ONE"),
                      ActiveDevice={"pumpLeds": 16, "fanLeds": 0},
                      devices={"0": fan(0, name="Pump", rgb="static", **pump), "1": fan(1, rgb="static", PumpModes={})})
        if template != "platinum.html":
            device["devices"]["0"]["PumpModes"] = {"40": "Quiet", "66": "Performance"} if template == "hydro.html" else fixed
    if template == "elite.html":
        values["RGBOverride"] = own(0, 1)
    if template == "cone.html":
        device["devices"]["0"].update(HasGpuSpeed=True, gpuRpm=2100, HasGpuTemperatures=True, gpuTemperatureString="36.0 °C")
        device["rgbDevices"] = {"0": light(0, "Front Left"), "1": light(1, "Front Right")}
        values.update(RGBOverride=own(0, 1), UseGpuTemperature=False)
    if template == "motherboard.html":
        modes = {"1": "PWM", "2": "BIOS"}
        device.update(product="X870E AORUS ELITE WIFI7", firmware="", RGBModes=None, devices={
            "1": fan(1, name="CPU Fan", headerMode=2, operatingModes=modes),
            "2": fan(2, name="Fan 2", headerMode=1, operatingModes=modes, label="Pump")})
        values = {}
    device["DeviceProfile"] = dict(values, **profile)
    return device


def initial_light(template="lnpro.html", **profile):
    """A lighting node, LT100, ST100, mouse mat, screen or NEXUS, with the fields of its upstream driver."""
    def light(channel, name, **fields):
        return dict({"channelId": channel, "deviceId": "LED-%d" % channel, "name": name, "description": "LED",
                     "rgb": "static", "label": "Set Label"}, **fields)

    def rows(*found):
        return {"row": {str(r): {"zones": {str(z): {"name": name, "color": rgb(0, 255, 255)} for z, name in zones}}
                        for r, zones in enumerate(found)}}

    def own(name, **fields):
        return dict({"name": name, "speed": 1, "direction": 0, "alternate": False, "startColor": rgb(0, 255, 255),
                     "endColor": rgb(255, 0, 0), "singleColor": False, "canAlternate": False, "noColor": False,
                     "hasDirection": False, "hasSpeed": False}, **fields)
    products = {"lncore.html": "LIGHTING NODE CORE", "lnpro.html": "LIGHTING NODE PRO", "lt100.html": "LT100",
                "st100.html": "ST100", "mm700.html": "MM700", "mm800.html": "MM800 RGB POLARIS",
                "xc7.html": "XC7 ELITE LCD", "nautilusLcd.html": "NAUTILUS LCD", "memory.html": "Memory", "nexus.html": "ICUE NEXUS"}
    device = {"serial": "LI1", "product": products[template], "firmware": "1.4.32", "Template": template,
              "userProfiles": {"default": {"Active": True}, "game": {"Active": False}}, "devices": {}}
    values = {}
    if template not in ("nautilusLcd.html", "nexus.html"):
        values["BrightnessSlider"] = 80
        device["RGBModes"] = ["off", "rainbow", "static"]
    if template in ("lncore.html", "lnpro.html"):
        device.update(devices={"0": light(0, "QL RGB Series Fan"), "1": light(1, "QL RGB Series Fan", label="Top")},
                      ExternalLedDevice=[{"Index": 1, "Name": "HD RGB Series Fan", "Total": 12},
                                         {"Index": 5, "Name": "QL RGB Series Fan", "Total": 34}],
                      ExternalLedDeviceAmount={str(i): "%d Devices" % i for i in range(7)},
                      HardwareModes={"0": "Color Pulse", "4": "Rainbow", "8": "Visor"})
        values.update(HardwareMode=0)
    if template == "lncore.html":
        values.update(ExternalHubDeviceType=5, ExternalHubDeviceAmount=2)
    if template == "lnpro.html":
        values["ExternalHubs"] = {"0": {"PortId": 0, "ExternalHubDeviceType": 5, "ExternalHubDeviceAmount": 2},
                                  "1": {"PortId": 1, "ExternalHubDeviceType": 0, "ExternalHubDeviceAmount": 0}}
    if template == "lt100.html":
        device["devices"] = {"0": light(0, "LT 100 #0"), "1": light(1, "LT 100 #1")}
        values.update(HardwareLight=1, HardwareLights={
            "1": own("Color Pulse", canAlternate=True, hasSpeed=True), "5": own("Rainbow", noColor=True, hasSpeed=True),
            "7": own("Sequential", singleColor=True, hasDirection=True, hasSpeed=True)})
    if template == "memory.html":
        module = {"memoryType": 5, "sku": "CMH32GX5M2B6000C30", "temperature": 41, "temperatureString": "41.0 °C", "ledChannels": 10}
        device.update(firmware="", SkuLine="VENGEANCE RGB DDR5", devices={
            "0": light(0, "VENGEANCE RGB DDR5", **module), "1": light(1, "VENGEANCE DDR5", **dict(module, ledChannels=0))})
        values["RGBOverride"] = {"0": {"0": {"Enabled": False, "RGBStartColor": rgb(0, 255, 255), "RGBMiddleColor": rgb(0, 0, 0),
                                              "RGBEndColor": rgb(255, 0, 0), "RgbModeSpeed": 1}}}
    if template in ("st100.html", "mm700.html"):
        device["RGBModes"].append("stand" if template == "st100.html" else "mousepad")
        values["Stand"] = rows([(1, "Logo")], [(2, ""), (3, ""), (4, "")], [(5, ""), (6, "")], [(7, ""), (8, ""), (9, "")]) \
            if template == "st100.html" else rows([(1, ""), (2, "LOGO")], [(3, "")])
    if template == "st100.html":
        bands = ("32", "64", "125", "250", "500", "1K", "2K", "4K", "8K", "16K")
        values["Equalizers"] = {str(i + 1): {"Name": name, "Value": 0} for i, name in enumerate(bands)}
    if template == "mm800.html":
        device["RGBModes"].append("mousepad")
        values["Mousepad"] = rows(*[[(n, str(n)), (16 - n, str(16 - n))] for n in range(1, 5)], [(n, str(n)) for n in range(5, 12)])
    if template in ("xc7.html", "nautilusLcd.html"):
        device.update(HasLCD=True, LCDModes={"2": "CPU Temperature", "9": "Time", "10": "Image / GIF"},
                      LCDRotations={"0": "default", "1": "90 degrees"})
        values.update(LCDMode=2, LCDRotation=0)
    if template == "xc7.html":
        device.update(Temperature=31.5, temperatureString="31.5 °C")
    if template == "nautilusLcd.html":
        device["LCDBrightnessLevels"] = {"1": "Off", "33": "33 %", "100": "100 %"}
        values["LCDBrightness"] = 100
    if template == "nexus.html":
        device.update(HasLCD=True, LCDModes={}, LCDProfiles={"profiles": {
            "default": {"name": "Default Data"}, "cpu-info": {"name": "CPU Statistics"}, "time-info": {"name": "Date & Time"}}})
        values["LCDMode"] = "cpu-info"
    if "RGBModes" in device:
        values["RGBProfile"] = "static"
    device["DeviceProfile"] = dict(values, **profile)
    return device


# XENEON EDGE: two sets of widgets, so all 16 can be checked (OpenLinkHub has 11 areas)
EDGE_AREAS = {
    1: [(1, 1), (2, 2), (3, 6), (4, 7), (5, 8), (6, 9), (7, 10), (8, 11), (9, 3), (10, 5), (11, 4)],
    2: [(1, 12), (2, 13), (3, 6), (4, 7), (5, 8), (6, 9), (9, 14), (10, 15), (11, 16)],
}
EDGE_NAMES = {1: ("Date / Time", "xeneon-clock"), 2: ("Weather", "xeneon-weather"),
              3: ("Media Player", "xeneon-media-player"), 4: ("Battery Status", "xeneon-battery-status"),
              5: ("Calendar", "xeneon-calendar"), 6: ("CPU Temp", "xeneon-cpu-temp"),
              7: ("CPU Load", "xeneon-cpu-load"), 8: ("GPU Temp", "xeneon-gpu-temp"),
              9: ("GPU Load", "xeneon-gpu-load"), 10: ("Device Temperature", "xeneon-device-temp"),
              11: ("Device RPM", "xeneon-device-rpm"), 12: ("Temperature History", "xeneon-temperature-history"),
              13: ("Cooling Overview", "xeneon-cooling-overview"), 14: ("Profile Shortcuts", "xeneon-profile-shortcuts"),
              15: ("Memory Usage", "xeneon-memory"), 16: ("Storage Overview", "xeneon-storage")}
# Settings saved in the device profile, on top of the upstream defaults
EDGE_SETTINGS = {
    2: {"city": "Amsterdam", "country": "Netherlands", "latitude": 52.37, "longitude": 4.89},
    10: {"deviceId": "HUB1", "channelId": 2, "headerText": "Pump"},
    11: {"deviceId": "HUB1", "channelId": 1, "headerText": "Fan"},
    12: {"source": "cpu"}, 13: {"deviceId": "HUB1"}, 14: {"deviceId": "KB1"},
}
# The saved layout of set 2: positions, a hidden widget and a custom HTML widget
EDGE_LAYOUT_2 = {"columns": 24, "rows": 12, "items": [
    {"widgetId": 12, "x": 0, "y": 0, "w": 8, "h": 7, "hidden": False},
    {"widgetId": 13, "x": 0, "y": 7, "w": 8, "h": 5, "hidden": False},
    {"widgetId": 9, "x": 0, "y": 0, "w": 1, "h": 1, "hidden": True},
    {"widgetId": 0, "custom": "crypto-ticker", "x": 12, "y": 8, "w": 4, "h": 4, "hidden": False},
]}
STATS_DEVICES = {"HUB1": {"Devices": {
    "1": {"Device": "iCUE LINK RX RGB", "TemperatureString": "", "Temperature": 0, "Speed": "700 RPM"},
    "2": {"Device": "iCUE LINK TITAN 360", "TemperatureString": "26.5 °C", "Temperature": 26.5, "Speed": "2400 RPM"},
    "3": {"Device": "Temperature probe", "TemperatureString": "30.0 °C", "Temperature": 30, "Speed": ""}}}}


def edge_widget(widget_id):
    name, template = EDGE_NAMES[widget_id]
    return dict({"id": widget_id, "name": name, "template": template}, **EDGE_SETTINGS.get(widget_id, {}))


def initial_edge(variant=1):
    areas = EDGE_AREAS[variant]
    return {
        "variant": variant, "layout": EDGE_LAYOUT_2 if variant == 2 else None, "revision": "r1",
        "device": {"serial": "EDGE1", "product": "XENEON EDGE", "Template": "xeneonedge.html",
                   "userProfiles": {"default": {"Active": True}},
                   "DeviceProfile": {"Brightness": 50, "Contrast": 50, "Backlight": 100, "ColorToneRed": 150,
                                     "ColorToneGreen": 126, "ColorToneBlue": 140,
                                     "WidgetAreas": {str(a): {"widgetId": w, "widget": edge_widget(w)}
                                                     for a, w in areas}}},
    }


# A small Home Assistant on the same port (its paths don't clash with OpenLinkHub's): token "test-token"
HA_TOKEN = "test-token"


def initial_home_assistant():
    return {
        "light.desk": {"entity_id": "light.desk", "state": "on", "attributes": {"friendly_name": "Desk lamp"}},
        "switch.fan": {"entity_id": "switch.fan", "state": "off", "attributes": {"friendly_name": "Fan"}},
        "sensor.living_temperature": {"entity_id": "sensor.living_temperature", "state": "21.4",
                                      "attributes": {"friendly_name": "Living room", "unit_of_measurement": "°C"}},
        "scene.movie": {"entity_id": "scene.movie", "state": "2026-11-11T00:00:00", "attributes": {"friendly_name": "Movie"}},
        "lock.front_door": {"entity_id": "lock.front_door", "state": "locked", "attributes": {"friendly_name": "Front door"}},
    }


class State:
    def __init__(self):
        self.home_assistant = initial_home_assistant()
        self.ha_calls = []
        self.profiles = initial_profiles()
        self.effects = {"HUB1": initial_effects(), "KB1": initial_effects()}
        self.psu = copy.deepcopy(PSU)
        self.keyboard = initial_keyboard()
        self.macros = initial_macros()
        self.headset = initial_headset()
        self.edge = initial_edge(int(os.environ.get("FAKE_EDGE") or 1))
        self.requests = []
        # Reads, kept apart so tests that count the changes keep working
        self.gets = []
        self.lock = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    state = State()

    def log_message(self, *args):
        pass

    def reply(self, body):
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def body(self):
        length = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(length) or b"{}")

    def ok(self, message):
        self.reply({"code": 200, "status": 1, "message": message})

    def refuse(self, message):
        self.reply({"code": 200, "status": 0, "message": message})

    # Reads answer status 0 with their data, like the real OpenLinkHub
    def home_assistant(self, method, body):
        """Home Assistant's REST API, with its 401 for a wrong token."""
        if self.headers.get("Authorization") != "Bearer " + HA_TOKEN:
            self.send_response(401)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        s = self.state
        if method == "GET" and self.path == "/api/":
            self.reply({"message": "API running."})
        elif method == "GET":
            self.reply(list(s.home_assistant.values()))
        elif self.path == "/api/template":
            text = json.dumps([{"name": "Living", "lights": ["light.desk"]}]).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(text)))
            self.end_headers()
            self.wfile.write(text)
        else:
            parts = self.path.split("/")              # "", "api", "services", domain, service
            domain, service = (parts + ["", ""])[3:5]
            target = body.get("entity_id")
            entity = s.home_assistant.get(target) if isinstance(target, str) else None
            s.ha_calls.append((domain, service, target if isinstance(target, str) else tuple(target or ())))
            if domain == "climate" and entity is not None and "temperature" in body:
                entity["attributes"]["temperature"] = body["temperature"]
            if entity is not None and service == "toggle":
                entity["state"] = "off" if entity["state"] == "on" else "on"
            self.reply([])

    def do_GET(self):
        s = self.state
        s.gets.append(self.path)
        if self.path in ("/api/states", "/api/"):
            self.home_assistant("GET", {})
            return
        if self.path == "/api/temperatures/":
            self.reply({"code": 200, "status": 0, "data": s.profiles})
        elif self.path.startswith("/api/temperatures/graph/"):
            name = self.path.rsplit("/", 1)[1]
            p = s.profiles.get(name)
            if p is None:
                self.reply({"code": 0, "status": 0, "message": "Non-existing speed profile"})
                return
            self.reply({"code": 200, "status": 1, "data": {
                k: {"sensor": p["sensor"], "points": v} for k, v in p["points"].items()}})
        elif self.path == "/api/devices/":
            self.reply({"code": 200, "status": 0, "devices": {
                "HUB1": {"Product": "iCUE LINK System Hub"}, "KB1": {"Product": "K100"},
                "PSU1": {"Product": "HX1500i"}, "HS1": {"Product": "HS80 MAX WIRELESS"},
                **({"EDGE1": {"Product": "XENEON EDGE"}} if s.edge is not None else {})}})
        elif self.path == "/api/devices/HUB1":
            self.reply({"code": 200, "status": 0, "device": HUB})
        elif self.path == "/api/devices/PSU1":
            self.reply({"code": 200, "status": 0, "device": s.psu})
        elif self.edge_read():
            pass
        elif self.keyboard_read():
            pass
        elif self.path == "/api/devices/HS1":
            self.reply({"code": 200, "status": 0, "device": s.headset})
        elif self.path == "/api/devices/KB1":
            self.reply({"code": 200, "status": 0, "device": s.keyboard})
        elif self.path.startswith("/api/color/"):
            serial = self.path.rsplit("/", 1)[1]
            if serial not in s.effects:
                self.reply({"code": 200, "status": 0, "message": "No such RGB profile"})
                return
            self.reply({"code": 200, "status": 1, "data": {"device": serial, "profiles": s.effects[serial]}})
        elif self.path == "/api/stats/memory":
            self.reply({"code": 200, "status": 1, "data": {"Total": 34359738368, "Used": 8589934592, "Available": 25769803776, "UsedPercent": 25, "SwapTotal": 8589934592, "SwapUsed": 1073741824, "SwapPercent": 12.5}})
        elif self.path == "/api/storageTemp":
            self.reply({"code": 200, "status": 1, "data": [
                {"Key": "hwmon1", "Model": "Test SSD", "Temperature": 30, "TemperatureString": "30.0 °C"}]})
        elif self.path in ("/api/cpuLoad", "/api/gpuLoad"):
            self.reply({"code": 200, "status": 1, "data": 12})
        else:
            self.reply({"code": 200, "status": 1, "data": "40.0 °C"})

    def data(self, data):
        # Keyboard and macro reads answer status 1, like OpenLinkHub
        self.reply({"code": 200, "status": 1, "data": data})

    def edge_read(self):
        """XENEON EDGE layout, its widget data and a fake weather service; False for other paths."""
        s = self.state
        path = self.path
        edge = s.edge
        if path == "/api/xeneonLayout":
            if edge is None:
                self.send_response(404)
                body = json.dumps({"status": 0, "message": "XENEON EDGE is not available"}).encode()
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return True
            areas = [{"areaId": a, "widgetId": w, "name": EDGE_NAMES[w][0], "template": EDGE_NAMES[w][1]}
                     for a, w in EDGE_AREAS[edge["variant"]]]
            self.reply({"status": 1, "data": {"serial": "EDGE1", "layout": edge["layout"], "areas": areas,
                                              "widgets": [], "revision": edge["revision"]}})
        elif path == "/api/devices/EDGE1" and edge is not None:
            self.reply({"code": 200, "status": 0, "device": edge["device"]})
        elif path == "/api/stats/devices":
            self.data(STATS_DEVICES)
        elif path == "/api/systray":
            self.data({"cpu_temp": "41.0 °C", "gpu_temp": "39.0 °C", "battery": {
                "HS1": {"Device": "HS80 MAX WIRELESS", "Level": 80}, "M1": {"Device": "M75 WIRELESS", "Level": 15}}})
        elif path == "/api/media/playback":
            self.data({"title": "Song", "artists": ["Artist"], "position": 65, "length": 200})
        elif path.startswith("/api/media/"):
            self.data("")
        elif path == "/api/cpuTemp/clean":
            self.data(41)
        elif path == "/api/gpuTemp/clean":
            self.data(78)
        elif path == "/api/stats/storage":
            self.data([{"MountPoint": "/", "Device": "/dev/nvme0n1p3", "Filesystem": "btrfs", "Total": 1000204886016,
                        "Used": 250051221504, "Available": 750153664512, "UsedPercent": 25.0, "AvailableData": True},
                       {"MountPoint": "/mnt/games", "Device": "/dev/sdb1", "Filesystem": "ext4", "Total": 0,
                        "Used": 0, "Available": 0, "UsedPercent": 0, "AvailableData": False}])
        elif path.startswith("/geocoding"):
            self.reply({"results": [{"name": "Utrecht", "country": "Nederland", "admin1": "Utrecht",
                                     "latitude": 52.09, "longitude": 5.12}]})
        elif path.startswith("/weather") and "minutely_15" in path:
            start = int(time.time()) // 900 * 900                 # rain from half an hour on, in UTC
            self.reply({"utc_offset_seconds": 0, "minutely_15": {
                "time": [time.strftime("%Y-%m-%dT%H:%M", time.gmtime(start + 900 * i)) for i in range(9)],
                "precipitation": [0, 0, 0.3, 0.6, 0.2, 0, 0, 0, 0]}})
        elif path.startswith("/weather"):
            self.reply({"current": {"temperature_2m": 12.4, "apparent_temperature": 10.1, "relative_humidity_2m": 81,
                                    "weather_code": 3, "wind_speed_10m": 14.2, "is_day": 1,
                                    "precipitation_probability": 20},
                        "hourly": {"time": ["2000-01-01T10:00", "2999-01-01T11:00", "2999-01-01T12:00",
                                            "2999-01-01T13:00", "2999-01-01T14:00", "2999-01-01T15:00"],
                                   "temperature_2m": [9, 11, 12, 13, 12, 10]}})
        else:
            return False
        return True

    def keyboard_keys(self):
        profile = self.state.keyboard["DeviceProfile"]
        for row in profile["Keyboards"][profile["Profile"]]["row"].values():
            for key_id, k in row["keys"].items():
                yield int(key_id), k

    def keyboard_read(self):
        """GETs for key assignments, macros, performance and dial colours; False for other paths."""
        s = self.state
        profile = s.keyboard["DeviceProfile"]
        path = self.path
        if path == "/api/keyboard/assignmentsTypes/KB1":
            self.data(ASSIGNMENT_TYPES)
        elif path == "/api/keyboard/assignmentsModifiers/KB1":
            modifiers = {"0": "None"}
            modifiers.update({str(i): k.get("keyNameInternal") or k["keyName"]
                              for i, k in self.keyboard_keys() if k.get("modifier")})
            self.data(modifiers)
        elif path == "/api/keyboard/getPerformance/KB1":
            self.data([{"name": name, "type": "checkbox", "value": profile[field], "internal": internal}
                       for name, field, internal in (
                           ("Disable Win Key", "DisableWinKey", "perf_winKey"),
                           ("Disable Shift + Tab", "DisableShiftTab", "perf_shiftTab"),
                           ("Disable Alt + Tab", "DisableAltTab", "perf_altTab"),
                           ("Disable Alt + F4", "DisableAltF4", "perf_altF4"))])
        elif path == "/api/keyboard/dial/getColors/KB1":
            self.data([{"Id": int(k), "Name": DIAL_OPTIONS[int(k)], "Color": v}
                       for k, v in sorted(profile["ControlDialColors"].items())])
        elif path == "/api/input/keyboard":
            self.data(INPUT_KEYS)
        elif path == "/api/input/media":
            self.data(MEDIA_KEYS)
        elif path == "/api/input/mouse":
            self.data(MOUSE_BUTTONS)
        elif path == "/api/devices/mouse":
            self.data({"MOUSE1": "M75 WIRELESS"})
        elif path == "/api/device/profiles/KB1":
            self.data(list(s.keyboard["userProfiles"]))
        elif path == "/api/macro/":
            self.data(s.macros)
        elif path.startswith("/api/macro/"):
            self.data(s.macros.get(path.rsplit("/", 1)[1]))
        else:
            return False
        return True

    def macro_change(self, method, body):
        """Macro requests, with the checks of upstream requests.go and macro.go."""
        s = self.state
        m = s.macros.get(str(body.get("macroId", -1)))
        if self.path == "/api/macro/new" and method == "PUT":
            name = body.get("macroName", "")
            if len(name) < 3 or not name.isalnum():
                self.refuse("Invalid macro name")
                return
            if any(v["name"].lower() == name.lower() for v in s.macros.values()):
                self.refuse("Unable to create macro profile")
                return
            new_id = max((int(k) for k in s.macros), default=0) + 1
            s.macros[str(new_id)] = {"id": new_id, "name": name, "repeat": 0, "repeatDelay": 0, "actions": {}}
            self.ok("Macro profile is created")
            return
        if m is None:
            self.refuse("Invalid macro selected")
            return
        if self.path == "/api/macro/profile" and method == "DELETE":
            del s.macros[str(m["id"])]
            self.ok("Macro profile is deleted")
        elif self.path == "/api/macro/value" and method == "DELETE":
            if m["actions"].pop(str(body.get("macroIndex")), None) is None:
                self.refuse("Unable to delete macro profile value")
                return
            self.ok("Macro value is deleted")
        elif self.path == "/api/macro/updateSettings":
            if body.get("macroRepeat", 0) < -1 or body.get("macroRepeatDelay", 0) < 0:
                self.refuse("Invalid macro loop value")
                return
            m["repeat"], m["repeatDelay"] = body["macroRepeat"], body["macroRepeatDelay"]
            self.ok("Macro settings are successfully updated")
        elif self.path == "/api/macro/updateValue":
            action = m["actions"].get(str(body.get("macroIndex")))
            if action is None:
                self.refuse("Unable to update macro profile value")
                return
            if not 0 <= body.get("actionRepeatValue", 0) <= 100:
                self.refuse("Invalid macro repeat value")
                return
            action.update(actionHold=body["pressAndHold"], actionRepeat=body["actionRepeatValue"],
                          actionRepeatDelay=body["actionRepeatDelay"], mousePositionX=body["mousePositionX"],
                          mousePositionY=body["mousePositionY"], mousePositionAbsolute=body["mousePositionAbsolute"])
            self.ok("Macro value is updated")
        elif self.path == "/api/macro/newValue":
            kind = body.get("macroType", 0)
            if not 3 <= kind <= 20 or (kind == 3 and body.get("macroValue", 0) == 0) or (
                    kind == 5 and body.get("macroDelay", 0) < 1) or (kind == 6 and not body.get("macroText")):
                self.refuse("Invalid macro value")
                return
            # Like upstream: the new index is the number of steps, so after a gap it replaces the last one
            m["actions"][str(len(m["actions"]))] = {
                "actionType": kind, "actionCommand": body["macroValue"], "actionDelay": body["macroDelay"],
                "actionHold": False, "actionRepeat": 0, "actionRepeatDelay": 0, "actionText": body["macroText"],
                "mousePositionX": body["mousePositionX"], "mousePositionY": body["mousePositionY"],
                "mousePositionAbsolute": body["mousePositionAbsolute"]}
            self.ok("Macro value is saved")
        else:
            self.refuse("unknown")

    def key_assignment(self, body):
        """updateKeyAssignment with the checks of ProcessChangeKeyAssignment and the K100."""
        kind, hold = body.get("keyAssignmentType", 0), body.get("pressAndHold", False)
        if kind == 10 and hold:
            self.refuse("Press and Hold is not allowed for macros")
            return
        if kind == 8 and not hold:
            self.refuse("Sniper requires Press and Hold")
            return
        for key_id, k in self.keyboard_keys():
            if key_id == body.get("keyIndex"):
                if k["onlyColor"]:
                    self.refuse("Unable to apply key assignment")
                    return
                # The K100 keeps these fields; it ignores the modifier and "retain original"
                k.update({"default": body.get("enabled", False), "actionType": kind,
                          "actionCommand": body.get("keyAssignmentValue", 0),
                          "deviceId": body.get("keyAssignmentValueString", ""), "actionHold": hold,
                          "toggleDelay": max(30, body.get("toggleDelay", 0))})
                self.ok("Key assignment is updated")
                return
        self.refuse("Unable to apply key assignment")

    def edge_change(self, body):
        """XENEON EDGE screen settings, with the limits of xeneonedge.go."""
        profile = self.state.edge["device"]["DeviceProfile"]
        fields = {"/api/brightness/gradual": ("brightness", "Brightness", 100),
                  "/api/contrast/gradual": ("contrast", "Contrast", 100),
                  "/api/backlight/gradual": ("backlight", "Backlight", 100)}
        if self.path in fields:
            key, name, top = fields[self.path]
            if not 0 <= body.get(key, -1) <= top:
                self.refuse("Invalid value")
                return
            profile[name] = body[key]
        elif self.path == "/api/colortone":
            kind = body.get("colorToneType")
            if kind not in (0, 1, 2) or not 0 <= body.get("colorTone", -1) <= 255:
                self.refuse("Invalid colour tone")
                return
            profile[("ColorToneRed", "ColorToneGreen", "ColorToneBlue")[kind]] = body["colorTone"]
        elif self.path == "/api/resetSettings":
            profile.update(Brightness=50, Contrast=50, Backlight=100, ColorToneRed=150, ColorToneGreen=126,
                           ColorToneBlue=140)
        else:
            self.refuse("unknown")
            return
        self.ok("Done")

    def headset_change(self, method, body):
        """Headset requests (deviceId HS1), with the checks of upstream requests.go and hs80maxW.go."""
        hs = self.state.headset
        profile = hs["DeviceProfile"]
        path = self.path
        if not hs["Connected"] and path == "/api/headset/updateKeyAssignment":
            self.refuse("Unable to apply key assignment")
            return
        if path == "/api/color":
            profile["RGBProfile"] = body["profile"]
        elif path == "/api/brightness/gradual":
            profile["BrightnessSlider"] = body["brightness"]
        elif path == "/api/headset/zoneColors":
            for zone, color in (body.get("colorZones") or {}).items():
                if zone in profile["ZoneColors"]:
                    profile["ZoneColors"][zone]["Color"] = rgb(color["red"], color["green"], color["blue"])
        elif path == "/api/headset/sleep":
            if not 0 <= body.get("sleepMode", -1) <= 60:
                self.refuse("Invalid sleep option")
                return
            profile["SleepMode"] = body["sleepMode"]
        elif path == "/api/headset/muteIndicator":
            if body.get("muteIndicator") not in (0, 1):
                self.refuse("Invalid indicator option")
                return
            profile["DisableMicIndicator"] = body["muteIndicator"]
        elif path == "/api/headset/sidetone":
            if body.get("sideTone") not in (0, 1):
                self.refuse("Invalid sidetone")
                return
            profile["SideTone"] = body["sideTone"]
        elif path == "/api/headset/sidetoneValue":
            if not 0 <= body.get("sideToneValue", -1) <= 100:
                self.refuse("Invalid sidetone")
                return
            if profile["SideTone"] != 1:
                self.refuse("Sidetone is not active")
                return
            profile["SideToneValue"] = body["sideToneValue"]
        elif path == "/api/headset/equalizer":
            values = body.get("equalizers") or {}
            if len(values) != 10 or any(not 1 <= int(k) <= 10 or not -12 <= v <= 12 for k, v in values.items()):
                self.refuse("Unable to update equalizer")
                return
            if all(profile["Equalizers"][k]["Value"] == v for k, v in values.items()):
                self.refuse("Nothing to update")
                return
            for k, v in values.items():
                profile["Equalizers"][k]["Value"] = v
        elif path == "/api/headset/updateKeyAssignment":
            if body.get("pressAndHold") and (body.get("onRelease") or body.get("keyAssignmentType") == 10):
                self.refuse("Press and Hold is not allowed")
                return
            button = hs["KeyAssignment"].get(str(body.get("keyIndex")))
            if button is None:
                self.refuse("Unable to apply key assignment")
                return
            button.update({"default": body["enabled"], "actionType": body["keyAssignmentType"],
                           "actionCommand": body["keyAssignmentValue"], "actionHold": body["pressAndHold"],
                           "onRelease": body["onRelease"]})
        elif path == "/api/userProfile/change":
            if body.get("userProfileName") not in hs["userProfiles"]:
                self.refuse("Non-existing profile")
                return
            for name, p in hs["userProfiles"].items():
                p["Active"] = name == body["userProfileName"]
        elif path == "/api/userProfile" and method == "PUT":
            name = body.get("userProfileName", "")
            if not name.isalnum():
                self.refuse("Profile name can only contain letters and numbers")
                return
            hs["userProfiles"][name] = {"Active": False}
            hs["profileOrder"].append(name)
        elif path == "/api/userProfile/delete" and method == "DELETE":
            name = body.get("userProfileName", "")
            if name == "default":
                self.refuse("Default profile is required")
                return
            p = hs["userProfiles"].get(name)
            if p is None or p["Active"]:
                self.refuse("Unable to delete active profile")
                return
            del hs["userProfiles"][name]
            hs["profileOrder"].remove(name)
        else:
            self.refuse("unknown")
            return
        self.ok("Done")

    def keyboard_change(self, body):
        """Applies a keyboard request to the fake state, with the checks OpenLinkHub does."""
        kb = self.state.keyboard
        profile = kb["DeviceProfile"]
        name = body.get("keyboardProfileName", "")
        if self.path == "/api/keyboard/updateKeyAssignment":
            self.key_assignment(body)
            return
        if self.path == "/api/keyboard/setPerformance":
            for field, internal in (("DisableWinKey", "perf_winKey"), ("DisableShiftTab", "perf_shiftTab"),
                                    ("DisableAltTab", "perf_altTab"), ("DisableAltF4", "perf_altF4")):
                profile[field] = bool(body.get(internal, False))
            self.ok("Keyboard performance is updated")
            return
        if self.path == "/api/keyboard/dial/setColors":
            for zone, color in (body.get("colorZones") or {}).items():
                if zone in profile["ControlDialColors"]:
                    profile["ControlDialColors"][zone] = rgb(color["red"], color["green"], color["blue"])
            self.ok("Control dial is updated")
            return
        if self.path == "/api/keyboard/color":
            if body.get("keyOption") != 3 or not body.get("keys"):
                self.refuse("Invalid key selected")
                return
            for row in profile["Keyboards"][profile["Profile"]]["row"].values():
                for key_id, k in row["keys"].items():
                    if int(key_id) in body["keys"]:
                        k["color"] = rgb(body["color"]["red"], body["color"]["green"], body["color"]["blue"])
        elif self.path == "/api/color":
            profile["RGBProfile"] = body["profile"]
        elif self.path == "/api/keyboard/profile/change":
            if name not in profile["Profiles"]:
                self.refuse("Non-existing profile")
                return
            profile["Profile"] = name
        elif self.path == "/api/keyboard/profile/new":
            if not name.isalnum():
                self.refuse("Profile name can only contain letters and numbers")
                return
            profile["Keyboards"][name] = copy.deepcopy(profile["Keyboards"][profile["Profile"]])
            profile["Profiles"].append(name)
            profile["Profile"] = name
        elif self.path == "/api/keyboard/profile/delete":
            if name == "default" or name not in profile["Profiles"]:
                self.refuse("Unable to delete profile")
                return
            profile["Profiles"].remove(name)
            del profile["Keyboards"][name]
            profile["Profile"] = "default"
        elif self.path == "/api/userProfile/change":
            for key_name, p in kb["userProfiles"].items():
                p["Active"] = key_name == body["userProfileName"]
        elif self.path == "/api/keyboard/layout":
            profile["Layout"] = body["keyboardLayout"]
        elif self.path == "/api/keyboard/pollingRate":
            profile["PollingRate"] = body["pollingRate"]
        elif self.path == "/api/keyboard/dial":
            profile["ControlDial"] = body["keyboardControlDial"]
        elif self.path == "/api/keyboard/debounceTime":
            profile["DebounceTime"] = body["debounceTime"]
        self.ok("Done")

    def do_PUT(self):
        s = self.state
        body = self.body()
        with s.lock:
            s.requests.append(("PUT", self.path, body))
            if body.get("deviceId") == "HS1":
                self.headset_change("PUT", body)
                return
            if self.path.startswith("/api/macro/"):
                self.macro_change("PUT", body)
                return
            if self.path.startswith("/api/keyboard/"):
                self.keyboard_change(body)
                return
            if self.path == "/api/color/change":
                fx = s.effects.get(body.get("deviceId"), {}).get(body.get("profile"))
                if fx is None:
                    self.refuse("Non-existing profile")
                    return
                if not 1 <= body.get("speed", 0) <= 10:
                    self.refuse("Invalid speed")
                    return
                fx.update(start=body["startColor"], middle=body["middleColor"], end=body["endColor"],
                          speed=body["speed"], alternateColors=body["alternateColors"],
                          rgbDirection=body["rgbDirection"])
                if "colorZones" in body:
                    fx["gradients"] = body["colorZones"]
                self.ok("RGB profile is updated")
                return
            if self.path == "/api/temperatures/updateGraph":
                p = s.profiles.get(body.get("profile"))
                if p is None:
                    self.refuse("Non-existing speed profile")
                    return
                if body.get("updateType") not in (0, 1):
                    self.refuse("Invalid update type")
                    return
                p["points"][str(body["updateType"])] = body["points"]
                self.ok("Speed profile is updated")
            else:
                self.refuse("unknown")

    def do_POST(self):
        s = self.state
        body = self.body()
        if self.path.startswith("/api/services/") or self.path == "/api/template":
            with s.lock:
                self.home_assistant("POST", body)
            return
        with s.lock:
            s.requests.append(("POST", self.path, body))
            if body.get("deviceId") == "EDGE1" and s.edge is not None:
                self.edge_change(body)
                return
            if body.get("deviceId") == "HS1":
                self.headset_change("POST", body)
                return
            if self.path.startswith("/api/macro/"):
                self.macro_change("POST", body)
                return
            if self.path.startswith("/api/keyboard/") or self.path == "/api/userProfile/change" or (
                    self.path == "/api/color" and body.get("deviceId") == "KB1"):
                self.keyboard_change(body)
                return
            if self.path == "/api/psu/speed":
                if body.get("deviceId") != "PSU1" or not 0 <= body.get("fanMode", -1) <= 10:
                    self.refuse("Invalid fan mode")
                    return
                s.psu["DeviceProfile"]["FanMode"] = body["fanMode"]
                self.ok("Fan mode is changed")
                return
            if self.path == "/api/temperatures/new":
                name = body.get("profile", "")
                if name in s.profiles:
                    self.refuse("Profile already exists")
                    return
                s.profiles[name] = {"sensor": body.get("sensor", 0), "sensorString": "CPU",
                                    "linear": body.get("linear", False), "zeroRpm": body.get("zeroRpm", False),
                                    "Hidden": False, "profiles": [{"id": 1, "min": 0, "max": 200}],
                                    "points": {"0": copy.deepcopy(PUMP_CURVE), "1": copy.deepcopy(CPU_CURVE)}}
                self.ok("Speed profile is saved")
            else:
                self.ok("Done")

    def do_DELETE(self):
        s = self.state
        body = self.body()
        with s.lock:
            s.requests.append(("DELETE", self.path, body))
            if body.get("deviceId") == "HS1":
                self.headset_change("DELETE", body)
                return
            if self.path.startswith("/api/macro/"):
                self.macro_change("DELETE", body)
                return
            if self.path.startswith("/api/keyboard/"):
                self.keyboard_change(body)
                return
            if s.profiles.pop(body.get("profile"), None) is None:
                self.refuse("Non-existing speed profile")
            else:
                self.ok("Speed profile is deleted")


def start(port=0):
    """Starts a fresh fake in a thread; returns (server, url, state)."""
    Handler.state = State()
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, "http://127.0.0.1:%d" % server.server_port, Handler.state


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 27099
    Handler.state = State()
    print("Fake OpenLinkHub on http://127.0.0.1:%d" % port)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
