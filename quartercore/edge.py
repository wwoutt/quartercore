# XENEON EDGE: a native fullscreen kiosk with the 16 OpenLinkHub widgets
# Author: wwoutt (2026-11-10), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Modified by wwoutt, 2026-11-11: own widgets 17-23 (network, power, GPU details, Home Assistant,
# processes, system info), not in OpenLinkHub.
# Modified by wwoutt, 2026-11-11: Home Assistant tiles with a status entity and own colour rules
# Modified by wwoutt, 2026-11-12: batteries of other devices (Razer, Bluetooth, ...) in the battery widget
# Modified by wwoutt, 2026-11-12: the GPU load gauge shows a running average (it jumped every second)
#   and only moves for a change of GPU_LOAD_STEP points or more
# Modified by wwoutt, 2026-12-23: widget 24, the live fan curve of a temperature profile
# Modified by wwoutt, 2026-12-23: widget 25, AIO liquid temperature and pump
# Modified by wwoutt, 2026-12-23: widget 26, power supply rails
# Modified by wwoutt, 2026-12-23: widget 27, energy costs (energy.py)
# Modified by wwoutt, 2026-12-23: widget 28, RGB effects for all devices at once
# Modified by wwoutt, 2026-12-23: widgets 29-33 (views in widgetviews.py): RGB brightness, headset,
#   microphone, battery alert, quiet mode
# Modified by wwoutt, 2026-12-23: widgets 34-38: fan grid, temperature sensors, firmware, CPU cores, CPU clocks
# Modified by wwoutt, 2026-12-23: widgets 39-43 (systemwidgets.py): CPU power, disk health, disk activity,
#   swap and zram, services
# Modified by wwoutt, 2026-12-23: widgets 44-48 (hostwidgets.py): updates, containers, board temperatures,
#   voltages, system log errors
# Modified by wwoutt, 2026-12-23: widgets 49-53 (gamewidgets.py): logins, kernel and drivers, FPS,
#   frame times, Steam
# Modified by wwoutt, 2026-12-23: widgets 54-58 (playwidgets.py): Steam launcher, Steam friends, power profile,
#   game mode, recording
# Modified by wwoutt, 2026-12-23: widgets 59-63 (onlinewidgets.py): ping, Discord voice, Twitch,
#   achievements, release countdown
# Modified by wwoutt, 2026-12-23: widgets 64-68 (deskwidgets.py): wishlist deals, controllers, tasks,
#   Pomodoro, stopwatch and timers
# Modified by wwoutt, 2026-12-23: widgets 69-73 (notewidgets.py): notepad, clipboard history, next appointment,
#   unread e-mail, world clocks
# Modified by wwoutt, 2026-12-23: widgets 74-78 (launchwidgets.py): date and week, countdown, today's timeline,
#   shortcut buttons, app launcher
# Modified by wwoutt, 2026-12-24: widgets 79-83 (desktopwidgets.py): window switcher, virtual desktops,
#   volume per device, volume per program, audio output
# Modified by wwoutt, 2026-12-24: widgets 84-88 (mediawidgets.py): spectrum, lyrics, Spotify playlists,
#   internet radio, podcasts
# Modified by wwoutt, 2026-12-24: widgets 89-93 (netwidgets.py): microphone level, speed test, network
#   devices, wifi and connection, VPN and Tailscale
# Modified by wwoutt, 2026-12-24: widgets 94-98 (homelabwidgets.py): external IP, ping monitor, TrueNAS,
#   cameras, doorbell
# Modified by wwoutt, 2026-12-24: widgets 99-103 (hawidgets.py): energy, thermostat, lights per room,
#   scenes, presence
# Modified by wwoutt, 2026-12-24: widgets 104-108 (hawidgets.py, infowidgets.py): appliances, parcels,
#   news, prices, rain
# Modified by wwoutt, 2026-12-24: widgets 109-113 (aroundwidgets.py): air and pollen, sun and moon, travel
#   time, departures, photos
# Modified by wwoutt, 2026-12-27: pages, any grid, more than one network, services and weather widget
# Modified by wwoutt, 2026-12-24: widgets 114-115 (dailywidgets.py): quote or word of the day, web page
#
# Native QML version of the OpenLinkHub kiosk page (web/xeneon.html and
# static/js/xeneon.js by Nikola Jurkovic) with the free layout of the fork
# wwoutt/OpenLinkHub (a 24 x 12 grid on 2560 x 720). The layout and widget
# settings are Quartercore's own (edgelayout.py, edgeeditor.py); the fork's
# /api/xeneonLayout is only read to take them over once. Custom HTML widgets
# from the widget store are not shown (native only).

import copy
import json
import os
import re
import threading
import time
from datetime import datetime, timedelta, timezone

from PySide6.QtCore import Property, QLocale, QObject, QSettings, QTimer, QUrl, QUrlQuery, Signal, Slot
from PySide6.QtGui import QDesktopServices
from PySide6.QtNetwork import QNetworkRequest

from .batteries import other_batteries
from .energy import EnergyMeter
from . import widgetviews as views
from . import systemwidgets as system
from . import hostwidgets as host
from . import gamewidgets as game
from . import playwidgets as play
from . import onlinewidgets as online
from . import deskwidgets as desk
from . import notewidgets as notes
from . import launchwidgets as launch
from . import desktopwidgets as desktop
from . import mediawidgets as mediaw
from . import netwidgets as net
from . import homelabwidgets as homelab
from . import hawidgets as haw
from . import infowidgets as info
from . import aroundwidgets as around
from . import dailywidgets as daily
from . import i18n

COLUMNS, ROWS = 24, 12
EDGE_WIDTH, EDGE_HEIGHT = 2560, 720
TICK_MS = 1000
# The GPU load gauge averages the last readings: nvidia-smi jumps 15 points from second to second,
# and every jump showed stripes on the XENEON EDGE (it hangs on the Intel port)
GPU_LOAD_AVERAGE = 5
GPU_LOAD_STEP = 3
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"


def N_(text):
    """Marks a text for translation; it is translated where it is shown."""
    return text


# Upstream database/xeneon/xeneon.json: the 16 widgets with their default settings
WIDGET_DEFAULTS = {
    1: {"name": "Date / Time", "template": "xeneon-clock", "textColor": "#e6e6e6", "fontSize": 80,
        "subTextColor": "#a1a1a1", "subFontSize": 50, "left": 0, "top": 0, "subLeft": 0, "subTop": 0,
        "hourFormat": "", "showSeconds": False, "dateFormat": ""},
    2: {"name": "Weather", "template": "xeneon-weather", "city": "New York", "country": "United States",
        "latitude": 40.7128, "longitude": -74.006, "refreshInterval": 10, "unit": "°C"},
    3: {"name": "Media Player", "template": "xeneon-media-player", "dataColor": "#38bdf8", "player": ""},
    4: {"name": "Battery Status", "template": "xeneon-battery-status", "dataColor": "#38bdf8", "lowAt": 20},
    5: {"name": "Calendar", "template": "xeneon-calendar", "dataColor": "#38bdf8", "weekStart": 0,
        "weekNumbers": False},
    6: {"name": "CPU Temp", "template": "xeneon-cpu-temp", "dataColor": "#FFC107", "max": 95,
        "headerText": "CPU Temperature", "unit": "°C", "textColor": "#a1a1a1", "warnAt": 0, "alarmAt": 0},
    7: {"name": "CPU Load", "template": "xeneon-cpu-load", "dataColor": "#38bdf8", "max": 100,
        "headerText": "CPU Usage", "unit": "%", "textColor": "#a1a1a1", "warnAt": 0, "alarmAt": 0},
    8: {"name": "GPU Temp", "template": "xeneon-gpu-temp", "dataColor": "#FFC107", "max": 85,
        "headerText": "GPU Temperature", "unit": "°C", "textColor": "#a1a1a1", "warnAt": 0, "alarmAt": 0},
    9: {"name": "GPU Load", "template": "xeneon-gpu-load", "dataColor": "#38bdf8", "max": 100,
        "headerText": "GPU Usage", "unit": "%", "textColor": "#a1a1a1", "warnAt": 0, "alarmAt": 0},
    10: {"name": "Device Temperature", "template": "xeneon-device-temp", "dataColor": "#FFC107", "max": 100,
         "headerText": "Device Temperature", "unit": "°C", "textColor": "#a1a1a1", "warnAt": 0, "alarmAt": 0},
    11: {"name": "Device RPM", "template": "xeneon-device-rpm", "dataColor": "#38bdf8", "max": 3000,
         "headerText": "Device RPM", "unit": "RPM", "textColor": "#a1a1a1", "warnAt": 0, "alarmAt": 0},
    12: {"name": "Temperature History", "template": "xeneon-temperature-history", "source": "cpu",
         "historyMinutes": 5, "max": 100, "unit": "°C", "headerText": "Temperature History",
         "dataColor": "#38bdf8", "textColor": "#e6e6e6", "subTextColor": "#a1a1a1", "fontSize": 48,
         "subFontSize": 15},
    13: {"name": "Cooling Overview", "template": "xeneon-cooling-overview", "max": 3000, "unit": "°C",
         "headerText": "Cooling Overview", "dataColor": "#38bdf8", "textColor": "#e6e6e6",
         "subTextColor": "#a1a1a1", "fontSize": 24, "subFontSize": 15},
    14: {"name": "Profile Shortcuts", "template": "xeneon-profile-shortcuts", "headerText": "Profile Shortcuts",
         "dataColor": "#38bdf8", "textColor": "#e6e6e6", "subTextColor": "#a1a1a1", "fontSize": 20,
         "subFontSize": 15},
    15: {"name": "Memory Usage", "template": "xeneon-memory", "fullAt": 90, "headerText": "Memory Usage",
         "dataColor": "#38bdf8", "textColor": "#e6e6e6", "subTextColor": "#a1a1a1", "fontSize": 36,
         "subFontSize": 15, "showSwap": True},
    16: {"name": "Storage Overview", "template": "xeneon-storage", "fullAt": 90, "headerText": "Storage Overview",
         "dataColor": "#38bdf8", "textColor": "#e6e6e6", "subTextColor": "#a1a1a1", "fontSize": 36,
         "subFontSize": 15, "storageSensor": "*", "unit": "°C"},
    # Quartercore's own widgets (not in OpenLinkHub)
    17: {"name": "Network", "template": "xeneon-network", "headerText": "Network", "dataColor": "#38bdf8",
         "uploadColor": "#f472b6", "interface": "", "rateUnit": "bytes", "historySeconds": 60},
    18: {"name": "Power", "template": "xeneon-power", "headerText": "Power", "dataColor": "#FFC107",
         "deviceId": "", "pricePerKwh": 0.30, "currency": "€", "historyMinutes": 5},
    19: {"name": "GPU Details", "template": "xeneon-gpu-details", "headerText": "GPU", "dataColor": "#38bdf8",
         "unit": "°C"},
    20: {"name": "Home Assistant", "template": "xeneon-homeassistant", "headerText": "Home Assistant",
         "dataColor": "#38bdf8", "entities": "", "refreshSeconds": 5},
    21: {"name": "Top Processes", "template": "xeneon-processes", "headerText": "Processes",
         "dataColor": "#38bdf8", "sortBy": "cpu", "count": 5},
    22: {"name": "System Info", "template": "xeneon-system", "headerText": "System", "dataColor": "#38bdf8"},
    23: {"name": "Home Assistant Buttons", "template": "xeneon-ha-buttons", "headerText": "",
         "dataColor": "#38bdf8", "entities": "", "refreshSeconds": 5},
    24: {"name": "Fan Curve", "template": "xeneon-fan-curve", "headerText": "Fan Curve", "dataColor": "#38bdf8",
         "profile": "Normal", "curve": "fans"},
    25: {"name": "AIO Cooler", "template": "xeneon-aio", "headerText": "AIO", "dataColor": "#38bdf8",
         "deviceId": "", "warnAt": 40, "historyMinutes": 10, "unit": "°C"},
    26: {"name": "Power Supply Rails", "template": "xeneon-psu-rails", "headerText": "Power Supply",
         "dataColor": "#FFC107", "deviceId": ""},
    27: {"name": "Energy Costs", "template": "xeneon-energy", "headerText": "Energy", "dataColor": "#FFC107",
         "deviceId": "", "pricePerKwh": 0.30, "currency": "€"},
    28: {"name": "RGB Effects", "template": "xeneon-rgb-effects", "headerText": "Lighting", "dataColor": "#38bdf8",
         "effects": ""},
    29: {"name": "RGB Brightness", "template": "xeneon-rgb-brightness", "headerText": "Brightness",
         "dataColor": "#38bdf8"},
    30: {"name": "Headset", "template": "xeneon-headset", "headerText": "Headset", "dataColor": "#38bdf8",
         "deviceId": ""},
    31: {"name": "Microphone", "template": "xeneon-microphone", "headerText": "Microphone", "dataColor": "#38bdf8"},
    32: {"name": "Battery Alert", "template": "xeneon-battery-alert", "headerText": "Batteries", "dataColor": "#4ade80",
         "limit": 20},
    33: {"name": "Quiet Mode", "template": "xeneon-quiet-mode", "headerText": "Fans", "dataColor": "#38bdf8",
         "quietProfile": "Quiet", "normalProfile": "Normal"},
    34: {"name": "Fan Grid", "template": "xeneon-fan-grid", "headerText": "Fans", "dataColor": "#38bdf8",
         "deviceId": "", "max": 3000},
    35: {"name": "Temperature Sensors", "template": "xeneon-sensors", "headerText": "Temperatures",
         "dataColor": "#FFC107", "deviceId": "", "unit": "°C", "warnAt": 50},
    36: {"name": "Firmware", "template": "xeneon-firmware", "headerText": "Firmware", "dataColor": "#38bdf8"},
    37: {"name": "CPU Cores", "template": "xeneon-cpu-cores", "headerText": "CPU cores", "dataColor": "#38bdf8"},
    38: {"name": "CPU Clocks", "template": "xeneon-cpu-clocks", "headerText": "CPU clocks", "dataColor": "#a78bfa"},
    39: {"name": "CPU Power", "template": "xeneon-cpu-power", "headerText": "CPU power", "dataColor": "#FFC107",
         "historySeconds": 60},
    40: {"name": "Disk Health", "template": "xeneon-disk-health", "headerText": "Disk health", "dataColor": "#4ade80"},
    41: {"name": "Disk Activity", "template": "xeneon-disk-activity", "headerText": "Disk activity",
         "dataColor": "#38bdf8"},
    42: {"name": "Swap", "template": "xeneon-swap", "headerText": "Swap", "dataColor": "#a78bfa"},
    43: {"name": "Services", "template": "xeneon-services", "headerText": "Services", "dataColor": "#4ade80",
         "services": "OpenLinkHub, quartercore-core"},
    44: {"name": "Updates", "template": "xeneon-updates", "headerText": "Updates", "dataColor": "#4ade80",
         "checkHours": 6},
    45: {"name": "Containers", "template": "xeneon-containers", "headerText": "Containers", "dataColor": "#38bdf8"},
    46: {"name": "Board Temperatures", "template": "xeneon-board-temps", "headerText": "Motherboard",
         "dataColor": "#FFC107", "unit": "°C", "warnAt": 70},
    47: {"name": "Voltages", "template": "xeneon-voltages", "headerText": "Voltages", "dataColor": "#38bdf8"},
    48: {"name": "System Log Errors", "template": "xeneon-journal", "headerText": "Log errors", "dataColor": "#f87171",
         "hours": 1},
    49: {"name": "Logins", "template": "xeneon-logins", "headerText": "Logins", "dataColor": "#38bdf8", "hours": 24},
    50: {"name": "Kernel and Drivers", "template": "xeneon-kernel", "headerText": "Kernel", "dataColor": "#4ade80"},
    51: {"name": "FPS", "template": "xeneon-fps", "headerText": "FPS", "dataColor": "#4ade80", "logFolder": "",
         "seconds": 60},
    52: {"name": "Frame Times", "template": "xeneon-frametime", "headerText": "Frame times", "dataColor": "#38bdf8",
         "logFolder": ""},
    53: {"name": "Steam", "template": "xeneon-steam", "headerText": "Steam", "dataColor": "#38bdf8"},
    54: {"name": "Steam Launcher", "template": "xeneon-steam-launcher", "headerText": "Play", "dataColor": "#38bdf8",
         "count": 6},
    55: {"name": "Steam Friends", "template": "xeneon-steam-friends", "headerText": "Friends", "dataColor": "#4ade80",
         "apiKey": "", "steamId": "", "show": "all"},
    56: {"name": "Power Profile", "template": "xeneon-power-profile", "headerText": "Power profile",
         "dataColor": "#FFC107"},
    57: {"name": "Game Mode", "template": "xeneon-game-mode", "headerText": "Game mode", "dataColor": "#a78bfa",
         "fanProfile": "", "normalProfile": "Normal"},
    58: {"name": "Recording", "template": "xeneon-recorder", "headerText": "Recording", "dataColor": "#f87171",
         "obsUrl": "ws://127.0.0.1:4455", "obsPassword": ""},
    59: {"name": "Ping", "template": "xeneon-ping", "headerText": "Ping", "dataColor": "#22d3ee",
         "host": "1.1.1.1", "port": 0},
    60: {"name": "Discord", "template": "xeneon-discord", "headerText": "Discord", "dataColor": "#818cf8",
         "clientId": "", "clientSecret": ""},
    61: {"name": "Twitch", "template": "xeneon-twitch", "headerText": "Twitch", "dataColor": "#a855f7",
         "clientId": "", "clientSecret": "", "channels": ""},
    62: {"name": "Achievements", "template": "xeneon-achievements", "headerText": "Achievements",
         "dataColor": "#facc15", "apiKey": "", "steamId": ""},
    63: {"name": "Release Countdown", "template": "xeneon-release", "headerText": "Release",
         "dataColor": "#fb923c", "appId": "", "gameName": "", "releaseDate": ""},
    64: {"name": "Wishlist Deals", "template": "xeneon-wishlist", "headerText": "Wishlist deals",
         "dataColor": "#4ade80", "minDiscount": 1, "steamId": "", "maxPrice": 0},
    65: {"name": "Controllers", "template": "xeneon-controllers", "headerText": "Controllers",
         "dataColor": "#38bdf8"},
    66: {"name": "Tasks", "template": "xeneon-tasks", "headerText": "Tasks", "dataColor": "#a3e635",
         "listEntity": ""},
    67: {"name": "Pomodoro", "template": "xeneon-pomodoro", "headerText": "Pomodoro", "dataColor": "#f87171",
         "workMinutes": 25, "breakMinutes": 5, "longBreakMinutes": 15, "rounds": 4, "autoStart": True},
    68: {"name": "Stopwatch and Timers", "template": "xeneon-timers", "headerText": "Timers",
         "dataColor": "#fbbf24", "presets": "1, 5, 10, 25"},
    69: {"name": "Notepad", "template": "xeneon-notes", "headerText": "Notes", "dataColor": "#fde047"},
    70: {"name": "Clipboard History", "template": "xeneon-clipboard", "headerText": "Clipboard",
         "dataColor": "#94a3b8", "count": 10},
    71: {"name": "Next Appointment", "template": "xeneon-appointment", "headerText": "Next appointment",
         "dataColor": "#60a5fa", "icsUrl": "", "calendarEntity": ""},
    72: {"name": "Unread Mail", "template": "xeneon-mail", "headerText": "Mail", "dataColor": "#f472b6",
         "imapHost": "", "imapPort": 993, "imapUser": "", "imapPassword": "", "folder": "INBOX"},
    73: {"name": "World Clocks", "template": "xeneon-world-clocks", "headerText": "World clocks",
         "dataColor": "#38bdf8", "zones": "Europe/London, America/New_York, Asia/Tokyo", "showSeconds": False,
         "hourFormat": ""},
    74: {"name": "Date and Week", "template": "xeneon-date-week", "headerText": "Date", "dataColor": "#38bdf8"},
    75: {"name": "Countdown", "template": "xeneon-countdown", "headerText": "Countdown", "dataColor": "#f472b6",
         "title": "", "date": "", "time": "", "yearly": False},
    76: {"name": "Today's Timeline", "template": "xeneon-timeline", "headerText": "Today", "dataColor": "#60a5fa",
         "icsUrl": "", "calendarEntity": "", "firstHour": 8, "lastHour": 20},
    77: {"name": "Shortcut Buttons", "template": "xeneon-shortcuts", "headerText": "Shortcuts",
         "dataColor": "#a78bfa", "buttons": "Screenshot=kde:org_kde_spectacle_desktop/RectangularRegionScreenShot"
                                            " | Overview=kde:kwin/Overview | Files=run:dolphin", "columns": 0},
    78: {"name": "App Launcher", "template": "xeneon-launcher", "headerText": "Apps", "dataColor": "#38bdf8",
         "apps": "org.kde.konsole, org.kde.dolphin, firefox, steam", "columns": 0},
    79: {"name": "Window Switcher", "template": "xeneon-windows", "headerText": "Windows", "dataColor": "#38bdf8",
         "count": 8},
    80: {"name": "Virtual Desktops", "template": "xeneon-desktops", "headerText": "Desktops",
         "dataColor": "#a78bfa"},
    81: {"name": "Device Volume", "template": "xeneon-volumes", "headerText": "Volume", "dataColor": "#4ade80",
         "showInputs": False},
    82: {"name": "Program Volume", "template": "xeneon-app-volumes", "headerText": "Programs",
         "dataColor": "#fbbf24"},
    83: {"name": "Audio Output", "template": "xeneon-audio-output", "headerText": "Output", "dataColor": "#f472b6", "columns": 0},
    84: {"name": "Music Spectrum", "template": "xeneon-spectrum", "headerText": "Spectrum", "dataColor": "#22d3ee",
         "bars": 32},
    85: {"name": "Lyrics", "template": "xeneon-lyrics", "headerText": "Lyrics", "dataColor": "#f472b6"},
    86: {"name": "Spotify Playlists", "template": "xeneon-spotify", "headerText": "Spotify", "dataColor": "#1ed760",
         "playlists": "Today's Top Hits=spotify:playlist:37i9dQZF1DXcBWIGoYBM5M | "
                      "RapCaviar=spotify:playlist:37i9dQZF1DX0XUsuxWHRQd"},
    87: {"name": "Internet Radio", "template": "xeneon-radio", "headerText": "Radio", "dataColor": "#fb923c",
         "stations": "Radio Paradise=https://stream.radioparadise.com/mp3-192 | "
                     "NPO Radio 2=https://icecast.omroep.nl/radio2-bb-mp3"},
    88: {"name": "Podcasts", "template": "xeneon-podcasts", "headerText": "Podcasts", "dataColor": "#a78bfa",
         "feeds": "", "count": 6},
    89: {"name": "Microphone Level", "template": "xeneon-mic-level", "headerText": "Microphone",
         "dataColor": "#4ade80"},
    90: {"name": "Speed Test", "template": "xeneon-speedtest", "headerText": "Speed test", "dataColor": "#38bdf8"},
    91: {"name": "Network Devices", "template": "xeneon-network-devices", "headerText": "Network",
         "dataColor": "#22d3ee", "names": "", "onlineOnly": False},
    92: {"name": "Connection", "template": "xeneon-connection", "headerText": "Connection", "dataColor": "#a78bfa"},
    93: {"name": "VPN", "template": "xeneon-vpn", "headerText": "VPN", "dataColor": "#4ade80"},
    94: {"name": "External IP", "template": "xeneon-external-ip", "headerText": "Internet", "dataColor": "#38bdf8",
         "hideIp": False},
    95: {"name": "Ping Monitor", "template": "xeneon-ping-monitor", "headerText": "Ping monitor",
         "dataColor": "#4ade80", "targets": "Cloudflare=1.1.1.1 | Google=8.8.8.8 | Quad9=9.9.9.9"},
    96: {"name": "TrueNAS", "template": "xeneon-truenas", "headerText": "TrueNAS", "dataColor": "#38bdf8",
         "url": "", "apiKey": "", "selfSigned": False},
    97: {"name": "Cameras", "template": "xeneon-cameras", "headerText": "Cameras", "dataColor": "#a78bfa",
         "frigateUrl": "", "cameraEntities": "", "refreshSeconds": 10},
    98: {"name": "Doorbell", "template": "xeneon-doorbell", "headerText": "Doorbell", "dataColor": "#fbbf24",
         "doorbellEntity": "", "cameraEntity": "", "showSeconds": 90, "refreshSeconds": 2},
    99: {"name": "Energy", "template": "xeneon-ha-energy", "headerText": "Energy", "dataColor": "#facc15",
         "solarPower": "", "gridPower": "", "invertGrid": False, "batteryPower": "", "homePower": "",
         "solarToday": "", "importToday": "", "exportToday": "", "refreshSeconds": 5},
    100: {"name": "Thermostat", "template": "xeneon-thermostat", "headerText": "Thermostat", "dataColor": "#fb923c",
          "climateEntity": "", "refreshSeconds": 5},
    101: {"name": "Lights per Room", "template": "xeneon-ha-rooms", "headerText": "Lights", "dataColor": "#fbbf24",
          "rooms": "", "refreshSeconds": 5},
    102: {"name": "Scenes", "template": "xeneon-ha-scenes", "headerText": "Scenes", "dataColor": "#a78bfa",
          "scenes": "", "refreshSeconds": 5},
    103: {"name": "Who Is Home", "template": "xeneon-presence", "headerText": "Home", "dataColor": "#4ade80",
          "people": "", "refreshSeconds": 10},
    104: {"name": "Appliances", "template": "xeneon-appliances", "headerText": "Appliances", "dataColor": "#38bdf8",
          "appliances": "", "notifyDone": True, "refreshSeconds": 10},
    105: {"name": "Parcels", "template": "xeneon-parcels", "headerText": "Parcels", "dataColor": "#f59e0b",
          "parcelEntities": "", "refreshSeconds": 60},
    106: {"name": "News", "template": "xeneon-news", "headerText": "News", "dataColor": "#f87171",
          "feedUrl": "https://feeds.bbci.co.uk/news/world/rss.xml", "count": 6, "refreshMinutes": 15},
    107: {"name": "Prices", "template": "xeneon-prices", "headerText": "Prices", "dataColor": "#4ade80",
          "crypto": "bitcoin, ethereum", "currency": "eur", "stocks": "", "refreshMinutes": 5},
    108: {"name": "Rain", "template": "xeneon-rain", "headerText": "Rain", "dataColor": "#38bdf8",
          "sameAsWeather": True, "latitude": 40.7128, "longitude": -74.006, "radar": "auto"},
    109: {"name": "Air and Pollen", "template": "xeneon-air", "headerText": "Air", "dataColor": "#4ade80",
          "sameAsWeather": True, "latitude": 40.7128, "longitude": -74.006},
    110: {"name": "Sun and Moon", "template": "xeneon-sun-moon", "headerText": "Sun and moon", "dataColor": "#fbbf24",
          "sameAsWeather": True, "latitude": 40.7128, "longitude": -74.006, "show": "both"},
    111: {"name": "Travel Time", "template": "xeneon-travel", "headerText": "Travel time", "dataColor": "#38bdf8",
          "routes": "", "travelEntities": "", "usualMinutes": 0, "refreshMinutes": 10},
    112: {"name": "Departures", "template": "xeneon-departures", "headerText": "Departures", "dataColor": "#f59e0b",
          "stop": "", "only": "all", "count": 6},
    113: {"name": "Photos", "template": "xeneon-photos", "headerText": "", "dataColor": "#a78bfa",
          "folder": "", "seconds": 15, "shuffle": True, "showName": False},
    114: {"name": "Quote of the Day", "template": "xeneon-daily", "headerText": "Of the day", "dataColor": "#a78bfa",
          "kind": "both", "ownFile": ""},
    115: {"name": "Web Page", "template": "xeneon-web-page", "headerText": "", "dataColor": "#38bdf8",
          "url": "", "zoom": 100, "reloadMinutes": 0, "stayOnSite": True, "touch": True},
}
HA_VIEWS = {"xeneon-ha-energy", "xeneon-thermostat", "xeneon-ha-rooms", "xeneon-ha-scenes", "xeneon-presence",
            "xeneon-appliances", "xeneon-parcels"}
HOME_ASSISTANT_TEMPLATES = {"xeneon-homeassistant", "xeneon-ha-buttons", "xeneon-doorbell", "xeneon-ha-energy",
                            "xeneon-thermostat", "xeneon-ha-rooms", "xeneon-ha-scenes", "xeneon-presence",
                            "xeneon-appliances", "xeneon-parcels"}
INFO_TEMPLATES = {"xeneon-news", "xeneon-prices", "xeneon-rain", "xeneon-air", "xeneon-travel", "xeneon-departures",
                  "xeneon-photos", "xeneon-daily"}
# Upstream default widget areas (xeneonedge.go, first save): area -> widget id
DEFAULT_AREAS = {1: 1, 2: 2, 3: 6, 4: 7, 5: 8, 6: 9, 9: 3, 10: 5, 11: 4}
# Where the upstream page (web/xeneon.html) puts each area, in grid cells:
# areas 1-2 left, the rings of areas 3-8 in pairs in the middle, areas 9-11 right
AREA_CELLS = {
    1: (0, 0, 8, 4), 2: (0, 4, 8, 8),
    3: (8, 0, 4, 4), 4: (12, 0, 4, 4), 5: (8, 4, 4, 4), 6: (12, 4, 4, 4), 7: (8, 8, 4, 4), 8: (12, 8, 4, 4),
    9: (16, 0, 8, 4), 10: (16, 4, 8, 4), 11: (16, 8, 8, 4),
}

# Open-Meteo weather codes (xeneon.js weatherCodeToLabel): label, day icon, night icon
WEATHER_CODES = {
    0: (N_("Clear sky"), "☀️", "🌙"), 1: (N_("Mainly clear"), "🌤️", "🌙"), 2: (N_("Partly cloudy"), "⛅", "⛅"),
    3: (N_("Overcast"), "☁️", "☁️"), 45: (N_("Fog"), "🌫️", "🌫️"), 48: (N_("Depositing rime fog"), "🌫️", "🌫️"),
    51: (N_("Light drizzle"), "🌦️", "🌦️"), 53: (N_("Drizzle"), "🌦️", "🌦️"),
    55: (N_("Dense drizzle"), "🌧️", "🌧️"), 56: (N_("Freezing drizzle"), "🌧️", "🌧️"),
    57: (N_("Dense freezing drizzle"), "🌧️", "🌧️"), 61: (N_("Slight rain"), "🌦️", "🌦️"),
    63: (N_("Rain"), "🌧️", "🌧️"), 65: (N_("Heavy rain"), "🌧️", "🌧️"),
    66: (N_("Freezing rain"), "🌧️", "🌧️"), 67: (N_("Heavy freezing rain"), "🌧️", "🌧️"),
    71: (N_("Slight snow"), "🌨️", "🌨️"), 73: (N_("Snow"), "🌨️", "🌨️"), 75: (N_("Heavy snow"), "❄️", "❄️"),
    77: (N_("Snow grains"), "❄️", "❄️"), 80: (N_("Rain showers"), "🌦️", "🌦️"),
    81: (N_("Rain showers"), "🌧️", "🌧️"), 82: (N_("Violent rain showers"), "⛈️", "⛈️"),
    85: (N_("Snow showers"), "🌨️", "🌨️"), 86: (N_("Heavy snow showers"), "❄️", "❄️"),
    95: (N_("Thunderstorm"), "⛈️", "⛈️"), 96: (N_("Thunderstorm with hail"), "⛈️", "⛈️"),
    99: (N_("Thunderstorm with hail"), "⛈️", "⛈️"),
}

# The data each kind of widget needs, polled every n ticks (seconds) like xeneon.js
SOURCES = {
    "cpuTemp": ("/api/cpuTemp/clean", 1), "cpuLoad": ("/api/cpuLoad", 1),
    "gpuTemp": ("/api/gpuTemp/clean", 1), "gpuLoad": ("/api/gpuLoad", 1),
    "systray": ("/api/systray", 1), "media": ("/api/media/playback", 1),
    "devices": ("/api/stats/devices", 2), "memory": ("/api/stats/memory", 2),
    "storage": ("/api/stats/storage", 5), "storageTemp": ("/api/storageTemp", 5),
}
NEEDS = {
    "xeneon-cpu-temp": ["cpuTemp"], "xeneon-cpu-load": ["cpuLoad"], "xeneon-gpu-temp": ["gpuTemp"],
    "xeneon-gpu-load": ["gpuLoad"], "xeneon-battery-status": ["systray"], "xeneon-media-player": ["media"],
    "xeneon-lyrics": ["media"], "xeneon-spotify": ["media"],
    "xeneon-device-temp": ["devices"], "xeneon-device-rpm": ["devices"], "xeneon-cooling-overview": ["devices"],
    "xeneon-memory": ["memory"], "xeneon-storage": ["storage", "storageTemp"],
    "xeneon-fan-curve": ["cpuTemp", "gpuTemp", "devices"],
    "xeneon-aio": ["devices"],
    "xeneon-battery-alert": ["systray"],
    "xeneon-fan-grid": ["devices"], "xeneon-sensors": ["devices"],
}
# Widgets that need the full device data of OpenLinkHub (/api/devices/<serial>)
FULL_DEVICE_TEMPLATES = {"xeneon-rgb-effects", "xeneon-rgb-brightness", "xeneon-headset", "xeneon-quiet-mode",
                         "xeneon-firmware"}
# Temperature profile sensors (OpenLinkHub): CPU, GPU, liquid (AIO), CPU + GPU
SENSOR_CPU, SENSOR_GPU, SENSOR_LIQUID, SENSOR_CPU_GPU = 0, 1, 2, 5
FAN_CURVE_REFRESH = 10   # seconds between reloading the profile curves
MEDIA_ACTIONS = {"previous", "stop", "play", "next", "volumeDown", "volumeUp", "mute"}


def find_edge_screen(screens):
    """The XENEON EDGE output: 2560 x 720, also when it is turned to portrait."""
    for screen in screens:
        size = screen.size()
        if sorted((size.width(), size.height())) == [EDGE_HEIGHT, EDGE_WIDTH]:
            return screen
    return None


# OpenLinkHub checks these four for every widget, also where its defaults leave them out
BASE_SETTINGS = {"textColor": "#e6e6e6", "subTextColor": "#a1a1a1", "fontSize": 36, "subFontSize": 15,
                 "dataColor": "#38bdf8", "hideTitle": False, "titleAlign": "", "cardColor": "#11151b",
                 "cardOpacity": 100, "cardBorder": True}


def widget_settings(widget_id, saved=None):
    """Upstream defaults for a widget, overlaid with the settings saved in the device profile."""
    settings = dict(copy.deepcopy(BASE_SETTINGS), **copy.deepcopy(WIDGET_DEFAULTS.get(widget_id, {})))
    for key, value in (saved or {}).items():
        if value not in (None, "") or key not in settings:
            settings[key] = value
    settings["id"] = widget_id
    return settings


def grow_down(items):
    """Measured widgets grow down to the next widget, like the fork's layout script."""
    shown = [i for i in items if not i.get("hidden")]
    for item in shown:
        if not item.get("measured"):
            continue
        bottom = ROWS
        for other in shown:
            overlaps = other["x"] < item["x"] + item["w"] and item["x"] < other["x"] + other["w"]
            if other is not item and overlaps and other["y"] > item["y"]:
                bottom = min(bottom, other["y"])
        item["h"] = max(item["h"], bottom - item["y"])


def build_items(areas, layout, profile_areas=None):
    """The widgets to show, with their grid cells and settings.

    areas: [{"areaId", "widgetId", "template", "name"}] from /api/xeneonLayout (or the defaults),
    layout: the saved layout or None, profile_areas: {areaId: {"widget": {...settings}}} from
    the device profile. Hidden widgets are left out; custom HTML widgets become placeholders.
    """
    saved = {}
    for item in (layout or {}).get("items") or []:
        key = "custom:" + item["custom"] if item.get("custom") else "widget:%d" % int(item.get("widgetId") or 0)
        saved[key] = item
    items = []
    for area in sorted(areas, key=lambda a: int(a.get("areaId") or 0)):
        widget_id = int(area.get("widgetId") or 0)
        if widget_id not in WIDGET_DEFAULTS:
            continue
        area_id = int(area.get("areaId") or 0)
        stored = ((profile_areas or {}).get(str(area_id)) or (profile_areas or {}).get(area_id) or {})
        settings = widget_settings(widget_id, stored.get("widget") if stored.get("widgetId", widget_id) == widget_id
                                   else None)
        position = saved.get("widget:%d" % widget_id)
        if position:
            cells = {k: int(position[k]) for k in ("x", "y", "w", "h")}
        else:
            x, y, w, h = AREA_CELLS.get(area_id, (0, 0, 4, 4))
            cells = {"x": x, "y": y, "w": w, "h": h}
        items.append(dict(cells, key="widget:%d" % widget_id, widgetId=widget_id,
                          template=settings["template"], name=area.get("name") or settings.get("name", ""),
                          settings=settings, hidden=bool(position and position.get("hidden")),
                          measured=not position))
    for key, position in saved.items():
        if key.startswith("custom:"):
            items.append({"key": key, "widgetId": 0, "template": "custom", "name": position["custom"],
                          "settings": {}, "hidden": bool(position.get("hidden")), "measured": False,
                          **{k: int(position[k]) for k in ("x", "y", "w", "h")}})
    grow_down(items)
    return [i for i in items if not i["hidden"]]


def default_areas():
    return [{"areaId": a, "widgetId": w, "template": WIDGET_DEFAULTS[w]["template"],
             "name": WIDGET_DEFAULTS[w]["name"]} for a, w in DEFAULT_AREAS.items()]


def to_unit(celsius, unit):
    return celsius * 9 / 5 + 32 if unit == "°F" else celsius


def number(value):
    """Numbers as OpenLinkHub sends them: 27, "27.0 °C", "686 RPM"; None when there is none."""
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().split(" ")[0]
    try:
        return float(text)
    except ValueError:
        return None


def format_bytes(value):
    """Binary units like formatResourceBytes in xeneon.js."""
    units = ["B", "KiB", "MiB", "GiB", "TiB", "PiB"]
    size, index = float(value or 0), 0
    while size >= 1024 and index < len(units) - 1:
        size /= 1024
        index += 1
    return ("%.0f" if index == 0 else "%.1f") % size + " " + units[index]


def network_view(history, settings):
    from .sensors import format_rate
    if not history:
        return {"available": False}
    bits = settings.get("rateUnit") == "bits"
    down, up = history[-1]
    top = max(max(d, u) for d, u in history) or 1
    return {"available": True, "down": format_rate(down, bits), "up": format_rate(up, bits),
            "downHistory": [d / top for d, _ in history], "upHistory": [u / top for _, u in history],
            "peak": format_rate(top, bits)}


def power_view(psu, history, settings):
    """Power from the wall (input) and to the computer (output), with the cost at the set price."""
    if not psu:
        return {"available": False}
    watts, output = float(psu.get("power") or 0), float(psu.get("outputPower") or 0)
    try:
        price = float(settings.get("pricePerKwh") or 0)
    except (TypeError, ValueError):
        price = 0.0
    currency = settings.get("currency") or ""
    top = max(history or [watts]) or 1
    return {"available": True, "watts": "%.0f W" % watts, "output": "%.0f W" % output,
            "efficiency": "%.0f %%" % (output / watts * 100) if watts > 0 and output > 0 else "",
            "costHour": "%s %.2f" % (currency, watts / 1000 * price) if price else "",
            "costDay": "%s %.2f" % (currency, watts / 1000 * price * 24) if price else "",
            "history": [v / top for v in history], "peak": "%.0f W" % top, "product": psu.get("product") or ""}


def gpu_details_view(temperature, load, details, settings):
    if temperature is None and not details:
        return {"available": False}
    d = details or {}

    def amount(value, unit, digits=0):
        return ("%." + str(digits) + "f %s") % (value, unit) if value is not None else "–"
    used, total = d.get("memoryUsed"), d.get("memoryTotal")
    temp = to_unit(temperature, settings.get("unit")) if temperature is not None else None
    return {"available": True, "name": d.get("name") or "GPU",
            "temperature": ("%.0f %s" % (temp, settings.get("unit") or "°C")) if temp is not None else "–",
            "load": load or 0, "loadText": amount(load, "%"),
            "memory": ("%.1f / %.1f GB" % (used / 1024, total / 1024)) if used is not None and total else "–",
            "memoryFraction": (used / total) if used is not None and total else 0,
            "power": amount(d.get("power"), "W") + (" / " + amount(d.get("powerLimit"), "W")
                                                     if d.get("powerLimit") else ""),
            "clock": amount(d.get("clock"), "MHz"), "memoryClock": amount(d.get("memoryClock"), "MHz"),
            "fan": amount(d.get("fan"), "%")}


def processes_view(rows, settings=None):
    """settings: "hide" (program names, separated by commas) and "count"."""
    if rows is None:
        return {"available": False, "rows": []}
    settings = settings or {}
    hidden = desktop.name_set(settings.get("hide"))
    rows = [r for r in rows if r["name"].lower() not in hidden][:int(settings.get("count") or len(rows) or 1)]
    return {"available": True, "rows": [
        {"name": r["name"], "cpu": "%.1f %%" % r["cpu"] if r.get("cpu") is not None else "…",
         "memory": format_bytes(r["memory"])} for r in rows]}


def uptime_text(seconds):
    if seconds is None:
        return "–"
    minutes = int(seconds // 60)
    days, hours, minutes = minutes // 1440, minutes // 60 % 24, minutes % 60
    return ("%d d %d h" % (days, hours)) if days else ("%d h %d min" % (hours, minutes))


def system_view(info):
    if not info:
        return {"available": False}
    load = info.get("load") or []
    return {"available": True, "host": info.get("host") or "", "os": info.get("os") or "",
            "kernel": info.get("kernel") or "", "cpu": info.get("cpu") or "",
            "uptime": uptime_text(info.get("uptime")), "load": "  ".join("%.2f" % v for v in load) or "–",
            "processes": str(info.get("processes") or "–")}


def sensor(devices, serial, channel):
    device = (devices or {}).get(serial or "") or {}
    return (device.get("Devices") or {}).get(str(channel))


def device_value(devices, settings, temperature):
    """Device temperature or RPM widget value, None when the sensor has none."""
    s = sensor(devices, settings.get("deviceId"), settings.get("channelId", 0))
    if not s:
        return None
    if temperature:
        return to_unit(float(s.get("Temperature") or 0), settings.get("unit")) if s.get("TemperatureString") else None
    return number(s.get("Speed")) if s.get("Speed") else None


def cooling_rows(devices, settings):
    """Cooling overview: every channel of one device with a temperature or speed."""
    device = (devices or {}).get(settings.get("deviceId") or "") or {}
    rows = []
    maximum = max(1, int(settings.get("max") or 3000))
    for channel, s in sorted((device.get("Devices") or {}).items(), key=lambda kv: int(kv[0])):
        if not s.get("TemperatureString") and not s.get("Speed"):
            continue
        rpm = number(s.get("Speed")) if s.get("Speed") else None
        temperature = s.get("Temperature")
        rows.append({
            "name": s.get("Device") or "",
            "temperature": "%.1f %s" % (to_unit(float(temperature), settings.get("unit")), settings.get("unit"))
                           if s.get("TemperatureString") and temperature is not None else "",
            "rpm": "%d RPM" % round(rpm) if rpm is not None else "",
            "fill": max(0.0, min(1.0, rpm / maximum)) if rpm is not None else -1,
        })
    return rows


def memory_view(data, full_at=0):
    if not data or (data.get("Total") or 0) <= 0:
        return {"available": False}
    percent = float(data.get("UsedPercent") or 0)
    return {
        "available": True, "percent": percent, "full": bool(full_at) and percent >= full_at,
        "used": format_bytes(data.get("Used")), "total": format_bytes(data.get("Total")),
        "free": format_bytes(data.get("Available")),
        "swapTotal": int(data.get("SwapTotal") or 0), "swapPercent": float(data.get("SwapPercent") or 0),
        "swapUsed": format_bytes(data.get("SwapUsed")), "swapSize": format_bytes(data.get("SwapTotal")),
    }


def storage_rows(data, settings):
    mount = settings.get("mountPoint") or ""
    picked = desktop.parse_pick(settings.get("mounts"))
    try:
        full_at = float(settings.get("fullAt") or 0)
    except (TypeError, ValueError):
        full_at = 0
    rows = []
    for fs in data or []:
        if picked and fs.get("MountPoint") not in picked:
            continue
        if mount and not picked and fs.get("MountPoint") != mount:
            continue
        percent = float(fs.get("UsedPercent") or 0)
        rows.append({
            "full": full_at > 0 and percent >= full_at,
            "mountPoint": picked.get(fs.get("MountPoint")) or fs.get("MountPoint") or "", "device": "%s · %s" % (fs.get("Device"), fs.get("Filesystem")),
            "hasData": bool(fs.get("AvailableData")), "percent": float(fs.get("UsedPercent") or 0),
            "used": format_bytes(fs.get("Used")), "total": format_bytes(fs.get("Total")),
            "free": format_bytes(fs.get("Available")),
        })
    return rows


def storage_temperatures(data, settings):
    wanted = settings.get("storageSensor") or ""
    if not wanted:
        return []
    rows = []
    for s in data or []:
        if wanted != "*" and s.get("Key") != wanted:
            continue
        value = number(s.get("Temperature"))
        if value is None:
            continue
        rows.append({"name": "%s / %s" % (s.get("Model"), s.get("Key")),
                     "value": "%.1f %s" % (to_unit(value, settings.get("unit")), settings.get("unit"))})
    return rows


def real_temperatures(devices):
    """/api/stats/devices without the temperatures that aren't there: OpenLinkHub gives a fan without
    a sensor 0.0 °C (iCUE LINK RX RGB, for example)."""
    if not isinstance(devices, dict):
        return devices
    return {serial: dict(device, Devices={
        channel: dict(s, TemperatureString="") if not s.get("Temperature") else s
        for channel, s in (device.get("Devices") or {}).items()}) for serial, device in devices.items()}


# Fans can have a temperature sensor too (iCUE LINK QX RGB), so the name of a pump goes first
PUMP_NAME = re.compile(r"TITAN|NAUTILUS|PUMP|AIO|\bH\d{2,3}i|\bXD\d", re.IGNORECASE)


def find_aio(devices, serial=""):
    """The AIO cooler: the device channel with both a temperature (liquid) and a speed (pump), on the
    chosen device or any; a pump by its name, else the fastest. Returns (name, liquid °C, pump RPM) or None."""
    found = []
    for key, device in sorted((devices or {}).items()):
        if serial and key != serial:
            continue
        for _channel, s in sorted((device.get("Devices") or {}).items(), key=lambda kv: int(kv[0])):
            if s.get("TemperatureString") and s.get("Speed") and s.get("Temperature"):
                found.append((s.get("Device") or "", float(s["Temperature"]), number(s.get("Speed"))))
    return max(found, key=lambda f: (bool(PUMP_NAME.search(f[0])), f[2] or 0), default=None)


def liquid_temperature(devices):
    """The AIO liquid temperature, None without an AIO."""
    aio = find_aio(devices)
    return aio[1] if aio else None


# ATX: the 12 V, 5 V and 3.3 V rails may differ 5 % from their nominal voltage
RAIL_TOLERANCE = 0.05
PSU_TEMPLATES = {"xeneon-power", "xeneon-psu-rails", "xeneon-energy"}


RGB_REFRESH = 15        # seconds between reading the devices' effects
# Effects that are not a look of their own: shown last in the widget
RGB_LAST = ("off",)


def rgb_device(device):
    """The effects of one device (/api/devices/<serial>) and its current one, None without RGB."""
    modes = [m for m in device.get("RGBModes") or [] if m]
    if not modes:
        return None
    channels = [c for c in (device.get("devices") or {}).values() if c.get("rgb")]
    current = channels[0]["rgb"] if channels else (device.get("DeviceProfile") or {}).get("RGBProfile") or ""
    return {"modes": modes, "current": current, "hub": bool(device.get("devices")),
            "product": device.get("product") or ""}


def rgb_effects_view(devices, settings, chosen=""):
    """RGB effects widget: one button per effect any device has (or the chosen ones)."""
    if devices is None:
        return {"available": False, "reason": "noOpenLinkHub"}
    if not devices:
        return {"available": False, "reason": "noDevices"}
    every = []
    for d in devices.values():
        for m in d["modes"]:
            if m not in every:
                every.append(m)
    wanted = [w.strip() for w in str(settings.get("effects") or "").split(",") if w.strip()]
    names = [w for w in wanted if w in every] if wanted else \
        sorted(every, key=lambda m: (m in RGB_LAST, m))
    currents = [d["current"] for d in devices.values() if d["current"]]
    active = chosen or (max(set(currents), key=currents.count) if currents else "")
    return {"available": True, "active": active, "count": len(devices),
            "effects": [{"name": m, "label": m[:1].upper() + m[1:],
                         "devices": sum(1 for d in devices.values() if m in d["modes"])} for m in names]}


def energy_view(available, totals, settings):
    """Energy widget: kWh and cost of today, this week and this month."""
    if not available and not any(totals.values()):
        return {"available": False}
    try:
        price = float(settings.get("pricePerKwh") or 0)
    except (TypeError, ValueError):
        price = 0.0
    currency = settings.get("currency") or ""
    rows = []
    for period in ("today", "week", "month"):
        kwh = totals.get(period, 0.0)
        rows.append({"period": period, "kwh": "%.2f kWh" % kwh,
                     "cost": ("%s %.2f" % (currency, kwh * price)).strip() if price else ""})
    return {"available": True, "rows": rows, "measuring": bool(available)}


def nominal_volts(name):
    """The nominal voltage in a rail name ("12V Rail" -> 12.0, "3.3V Rail" -> 3.3), None if none."""
    import re
    match = re.search(r"(\d+(?:[.,]\d+)?)\s*V\b", name or "")
    return float(match.group(1).replace(",", ".")) if match else None


def rails_view(psu):
    """Power supply rails: voltage, current and power, with a warning outside the ATX tolerance."""
    if not psu:
        return {"available": False}
    rails = psu.get("rails") or []
    total = sum(r.get("watts") or 0 for r in rails) or 1
    rows = []
    for r in rails:
        volts, nominal = r.get("volts"), nominal_volts(r.get("name"))
        off = (volts - nominal) / nominal if volts is not None and nominal else None
        rows.append({"name": r.get("name") or "",
                     "volts": "%.2f V" % volts if volts is not None else "–",
                     "amps": "%.1f A" % r["amps"] if r.get("amps") is not None else "–",
                     "watts": "%.0f W" % r["watts"] if r.get("watts") is not None else "–",
                     "share": (r.get("watts") or 0) / total,
                     "deviation": "%+.1f %%" % (off * 100) if off is not None else "",
                     "warning": off is not None and abs(off) > RAIL_TOLERANCE})
    fans = psu.get("fans") or []
    temps = psu.get("temperatures") or []
    return {"available": True, "product": psu.get("product") or "", "rows": rows,
            "temperature": temps[0]["value"] if temps else "",
            "fan": "%d RPM" % fans[0]["rpm"] if fans else "",
            "inputVoltage": "%.0f V" % psu["inputVoltage"] if psu.get("inputVoltage") else ""}


def aio_view(aio, history, settings):
    """AIO widget: liquid temperature, pump speed, and the liquid temperature of the last minutes."""
    if aio is None:
        return {"available": False}
    name, liquid, rpm = aio
    unit = settings.get("unit") or "°C"
    try:
        warn = float(settings.get("warnAt") or 40)
    except (TypeError, ValueError):
        warn = 40.0
    low, high = 20.0, max(warn + 5, 45.0)
    return {"available": True, "name": name,
            "liquid": "%.1f %s" % (to_unit(liquid, unit), unit),
            "warning": liquid >= warn,
            "pump": "%d RPM" % round(rpm) if rpm is not None else "–",
            "history": [max(0.0, min(1.0, (t - low) / (high - low))) for t in history]}


def profile_temperature(sensor_id, cpu, gpu, devices):
    """The temperature a profile follows, None when Quartercore can't read that sensor."""
    if sensor_id == SENSOR_CPU:
        return cpu
    if sensor_id == SENSOR_GPU:
        return gpu
    if sensor_id == SENSOR_LIQUID:
        return liquid_temperature(devices)
    if sensor_id == SENSOR_CPU_GPU:
        known = [t for t in (cpu, gpu) if t is not None]
        return max(known) if known else None
    return None


def curve_speed(points, temperature):
    """The speed (%) a curve gives at a temperature, straight between the points."""
    if not points or temperature is None:
        return None
    if temperature <= points[0]["x"]:
        return float(points[0]["y"])
    for a, b in zip(points, points[1:]):
        if temperature <= b["x"]:
            if b["x"] == a["x"]:
                return float(b["y"])
            return a["y"] + (b["y"] - a["y"]) * (temperature - a["x"]) / (b["x"] - a["x"])
    return float(points[-1]["y"])


def fan_curve_view(profile, graph, temperature, settings):
    """Fan curve widget: the curve scaled to 0..1, and a dot at the current temperature.
    profile: the profile from /api/temperatures/ (None when unknown), graph: its curves."""
    if profile is None:
        return {"available": False, "reason": "noProfile"}
    curve = "pump" if settings.get("curve") == "pump" else "fans"
    points = sorted((graph or {}).get("0" if curve == "pump" else "1", {}).get("points") or [],
                    key=lambda p: p["x"])
    if len(points) < 2:
        return {"available": False, "reason": "noCurve", "profile": settings.get("profile") or ""}
    sensor_id = profile.get("sensor", SENSOR_CPU)
    top = 60 if sensor_id == SENSOR_LIQUID else 100
    shown = [p for p in points if p["x"] < top] + [{"x": top, "y": curve_speed(points, top)}]
    speed = curve_speed(points, temperature)
    dot = None
    if temperature is not None:
        dot = {"x": max(0.0, min(1.0, temperature / top)), "y": speed / 100}
    return {"available": True, "profile": settings.get("profile") or "", "sensor": profile.get("sensorString") or "",
            "curve": curve, "top": top,
            "points": [{"x": p["x"] / top, "y": max(0.0, min(1.0, p["y"] / 100))} for p in shown],
            "dot": dot,
            "temperature": "%.0f °C" % temperature if temperature is not None else "–",
            "speed": "%.0f %%" % speed if speed is not None else "–"}


def running_average(values, value, size=GPU_LOAD_AVERAGE):
    """Adds value to the list values (at most size long) and returns their rounded mean;
    None (no reading) empties the list, so a stale average is not shown."""
    if value is None:
        values.clear()
        return None
    values.append(value)
    del values[:-size]
    return round(sum(values) / len(values))


def steady(shown, value, step=GPU_LOAD_STEP):
    """Keeps the shown value until value differs by step or more, so small wobbles
    don't redraw the gauge; None (no reading) is shown at once."""
    if shown is None or value is None or abs(value - shown) >= step:
        return value
    return shown


def battery_rows(systray, settings, others=None):
    """OpenLinkHub's batteries, then the ones Quartercore reads itself (batteries.py)."""
    wanted = settings.get("batteryDevice") or ""
    picked = desktop.parse_pick(settings.get("batteries"))
    low_at = int(number(settings.get("lowAt")) or 20)
    rows = []
    found = sorted(((systray or {}).get("battery") or {}).items()) + sorted((others or {}).items())
    for serial, d in found:
        if picked and serial not in picked:
            continue
        if wanted and not picked and wanted != serial:
            continue
        level = max(0, min(100, int(number(d.get("Level")) or 0)))
        rows.append({"name": picked.get(serial) or d.get("Device") or serial, "level": level,
                     "charging": bool(d.get("Charging")), "low": level <= low_at})
    return rows


def format_time(seconds):
    seconds = max(0, int(number(seconds) or 0))
    return "%d:%02d" % (seconds // 60, seconds % 60)


def media_view(data):
    if not isinstance(data, dict):
        return {"available": False}
    position, length = number(data.get("position")) or 0, number(data.get("length")) or 0
    artists = data.get("artists") or []
    return {"available": True, "title": data.get("title") or "N/A",
            "artist": ", ".join(artists) if isinstance(artists, list) and artists else "N/A",
            "position": format_time(position), "length": format_time(length),
            "progress": max(0.0, min(1.0, position / length)) if length > 0 else 0.0}


def history_path(samples, now, minutes, maximum, width=600, height=140):
    """Line segments of the temperature history (xeneon.js drawHistory), split at gaps of 6 s."""
    window = minutes * 60.0
    segments, current, last = [], [], None
    for t, value in samples:
        if value is None or (last is not None and t - last > 6):
            if current:
                segments.append(current)
            current = []
        if value is not None:
            x = width * (t - now + window) / window
            y = (height - 1) - max(0.0, min(1.0, value / max(1, maximum))) * (height - 2)
            current.append([round(x, 2), round(y, 2)])
        last = t
    if current:
        segments.append(current)
    return segments


def weather_query(settings):
    """Query of the Open-Meteo request, as fetchWeatherForLocation in xeneon.js."""
    unit = "fahrenheit" if settings.get("unit") == "°F" else "celsius"
    return {
        "latitude": settings.get("latitude"), "longitude": settings.get("longitude"),
        "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m,"
                   "is_day,precipitation_probability",
        "hourly": "temperature_2m", "forecast_hours": 8, "timezone": "auto",
        "temperature_unit": unit, "wind_speed_unit": "kmh",
    }


def weather_view(data, settings, now=None):
    current = data.get("current") or {}
    hourly = data.get("hourly") or {}
    code = WEATHER_CODES.get(current.get("weather_code"))
    is_day = current.get("is_day") == 1
    unit = "°F" if settings.get("unit") == "°F" else "°C"
    forecast = []
    if now is None:
        # The hours are in the time zone of the city (timezone=auto); compare them
        # with the time there, not with the time here
        offset = data.get("utc_offset_seconds")
        now = (datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(seconds=offset)
               if offset is not None else datetime.now())
    for t, temperature in zip(hourly.get("time") or [], hourly.get("temperature_2m") or []):
        try:
            moment = datetime.fromisoformat(t)
        except ValueError:
            continue
        if moment > now and len(forecast) < 4:
            forecast.append({"time": moment.strftime("%H:%M"), "temp": "%d°" % round(temperature)})
    while len(forecast) < 4:
        forecast.append({"time": "--:--", "temp": "--°"})
    feels = current.get("apparent_temperature", current.get("temperature_2m")) or 0
    return {
        "available": True,
        "location": "%s, %s" % (settings.get("city") or "", settings.get("country") or ""),
        "condition": code[0] if code else N_("Unknown"), "icon": (code[1] if is_day else code[2]) if code else "🌡️",
        "temperature": "%d" % round(current.get("temperature_2m") or 0), "unit": unit,
        "feelsLike": "%d%s" % (round(feels), unit),
        "humidity": "%d%%" % round(current.get("relative_humidity_2m") or 0),
        "wind": "%d km/h" % round(current.get("wind_speed_10m") or 0),
        "rain": "%d%%" % round(current.get("precipitation_probability") or 0),
        "updated": datetime.now().strftime("%H:%M"),
        "forecast": [] if settings.get("hideForecast") else forecast,
    }


def calendar_days(year, month, week_start_sunday, today):
    """42 day cells (6 weeks) like renderCalendar in xeneon.js."""
    first = datetime(year, month, 1)
    offset = (first.isoweekday() % 7 + (0 if week_start_sunday else 6)) % 7
    next_month = datetime(year + month // 12, month % 12 + 1, 1)
    days_in_month = (next_month - first).days
    previous = datetime(year - (month == 1), (month - 2) % 12 + 1, 1)
    days_in_previous = (first - previous).days
    cells = []
    for i in range(42):
        if i < offset:
            day, cell_month, cell_year, muted = days_in_previous - offset + i + 1, previous.month, previous.year, True
        elif i >= offset + days_in_month:
            day, cell_month, cell_year, muted = i - offset - days_in_month + 1, next_month.month, next_month.year, True
        else:
            day, cell_month, cell_year, muted = i - offset + 1, month, year, False
        weekday = datetime(cell_year, cell_month, day).isoweekday()
        cells.append({"day": day, "muted": muted, "weekend": weekday >= 6,
                      "week": datetime(cell_year, cell_month, day).isocalendar()[1],
                      "today": (cell_year, cell_month, day) == (today.year, today.month, today.day)})
    return cells


class Edge(QObject):
    """Live data for the XENEON EDGE widgets (kiosk window and editor preview).

    The layout comes from EdgeEditor (quartercore/edgeeditor.py). CPU, GPU,
    memory, storage and the media player are read by Quartercore itself
    (sensors.py, media.py); device sensors, batteries and device profiles
    still come from OpenLinkHub until those devices move (roadmap part 2).
    """
    itemsChanged = Signal()
    dataChanged = Signal()
    statusChanged = Signal()
    clockChanged = Signal()
    screenChanged = Signal()
    pageChanged = Signal()

    def __init__(self, backend, parent=None, sensors=None, media=None, home_assistant=None, energy=None):
        super().__init__(parent or backend)
        from . import media as media_module, sensors as sensors_module
        self.backend = backend
        self.home_assistant = home_assistant
        if home_assistant is not None:
            home_assistant.statesChanged.connect(self._rebuild)
        self._network_rate = getattr(sensors or sensors_module, "NetworkRate", sensors_module.NetworkRate)
        self._network = {}
        self._processes = getattr(sensors or sensors_module, "ProcessTop", sensors_module.ProcessTop)()
        self._system_info = getattr(sensors or sensors_module, "system_info", sensors_module.system_info)
        self._net_history = {}
        self._power_history = []
        self._aio_history = []
        self.energy = energy or EnergyMeter()
        self._rgb_chosen = ""
        self._brightness_chosen = None
        self._brightness_at = 0.0
        self._microphone = None
        self._cpu_cores = views.CpuCores()
        self._cpu_power = system.CpuPower()
        self._power_history = []
        self._disk_activity = system.DiskActivity()
        self._disk_models = system.disk_models()
        self._udisks = system.UDisks()
        self._services = system.Services()
        self._busy = set()
        self._updates = host.Updates()
        self._updates_checked = ""
        self._containers = host.Containers()
        self._journal = host.JournalErrors()
        self._logins = game.Logins()
        self._mangohud = game.MangoHud()
        self._steam = game.Steam()
        self._friends = play.SteamFriends()
        self._power_profiles = play.PowerProfiles()
        self._dnd = None
        self._game_mode = None
        self._obs = None
        self._pings = {}
        self._wishlist = desk.Wishlist()
        self._notes = notes.Notes()
        self._clipboard = None
        self._clip_items = []
        self._ics = notes.IcsCalendar()
        self._mailbox = notes.Mailbox()
        self._key_tool = launch.key_tool()
        self._windows = None
        self._desktops = desktop.Desktops()
        self._audio = desktop.Audio()
        self._capture = mediaw.Capture()
        self._mic = net.MicCapture()
        self._mic_level = {"rms": 0.0, "peak": 0.0}
        self._speedtest = None
        self._neighbours = net.Neighbours()
        self._connection = net.Connection()
        self._vpn = net.Vpn()
        self._ping_monitors = {}
        self._truenas = homelab.TrueNas()
        self._doorbells = {}
        self._appliances_running = {}
        self._places = {}
        self._stops = {}
        self._photo_index = {}
        self._player = None
        self._spectrum = []
        self.spectrum_timer = QTimer(self, interval=50, timeout=self._spectrum_frame)
        self._local_tasks = desk.LocalTasks()
        self._pomodoro = desk.Pomodoro()
        self._clocks = desk.Clocks()
        self._discord = online.Discord()
        self._twitch = online.Twitch()
        self._achievements = online.Achievements()
        self._steam_store = online.SteamRelease()
        self._ha_at = 0
        self._items = []
        self._preview = []
        self._data = {}
        self._raw = {}
        self._status = ""
        self._history = {}
        self._weather_at = {}
        self._weather_key = None
        self._pages = [{"name": "", "when": "", "from": "", "to": ""}]
        self._page = 0
        self._grid = (COLUMNS, ROWS)
        self._ticks = 0
        self._kiosk = self._previewing = False
        self._profiles = {}
        self._screen_name = ""
        self.sensors = sensors or sensors_module
        self.cpu_load = self.sensors.CpuLoad()
        self.gpu = self.sensors.GpuReader(self)
        self.gpu.updated.connect(self._gpu_done)
        self._gpu_loads = []
        self._gpu_load_shown = None
        self.media_player = media or media_module.Media(self)
        self.media_player.updated.connect(self._media_done)
        # Tests and screenshots with the fake point this at the fake OpenLinkHub
        self.weather_url = os.environ.get("QUARTERCORE_WEATHER_URL") or WEATHER_URL
        self.tick_timer = QTimer(self, interval=TICK_MS, timeout=self._tick)

    @property
    def api(self):
        return self.backend.api

    # --- properties for QML ---

    @Property("QVariantList", notify=itemsChanged)
    def items(self):
        return self._items

    @Property("QVariantMap", notify=dataChanged)
    def data(self):
        return self._data

    @Property(str, notify=statusChanged)
    def status(self):
        return self._status

    @Property(str, notify=screenChanged)
    def screenName(self):
        """Name of the output the kiosk uses, empty when no XENEON EDGE screen is found."""
        return self._screen_name

    def set_screen_name(self, name):
        if name != self._screen_name:
            self._screen_name = name
            self.screenChanged.emit()

    @Property(int, notify=itemsChanged)
    def columns(self):
        return self._grid[0]

    @Property(int, notify=itemsChanged)
    def rows(self):
        return self._grid[1]

    @Property("QVariantList", notify=itemsChanged)
    def pages(self):
        return self._pages

    @Property(int, notify=pageChanged)
    def page(self):
        """The page the kiosk shows."""
        return self._page

    @Slot(int)
    def showPage(self, page):
        page = max(0, min(len(self._pages) - 1, int(page)))
        if page != self._page:
            self._page = page
            self.pageChanged.emit()

    @Property(str, notify=clockChanged)
    def clockTime(self):
        return datetime.now().strftime("%H:%M")

    # --- running ---

    def _update_running(self):
        if self._kiosk or self._previewing:
            if not self.tick_timer.isActive():
                self.tick_timer.start()
                self._tick()
        else:
            self.tick_timer.stop()

    @Slot(bool)
    def setActive(self, active):
        """Polls only while the XENEON EDGE window (or the editor preview) is shown."""
        self._kiosk = bool(active)
        self._update_running()

    @Slot(bool)
    def setPreview(self, active):
        self._previewing = bool(active)
        self._update_running()

    def set_items(self, items, pages=None, grid=None):
        """The widgets the kiosk shows (from the saved layout)."""
        self._items = items
        if pages is not None:
            self._pages = pages
        if grid is not None:
            self._grid = tuple(grid)
        self.itemsChanged.emit()
        self.showPage(self._page)       # the page may be gone
        self._weather_at = {}
        self._rebuild()
        if self.tick_timer.isActive():
            self._tick()

    def set_preview_items(self, items):
        """Widgets of the editor that aren't saved yet, so the preview has data too."""
        self._preview = items
        self._rebuild()

    def _all(self):
        seen, items = set(), []
        for item in self._items + self._preview:
            if item["key"] not in seen:
                seen.add(item["key"])
                items.append(item)
        return items

    def _templates(self):
        return {i["template"] for i in self._all()}

    def _shown_templates(self):
        """The widgets on the screen now; the audio widgets only listen while they are."""
        return {i["template"] for i in self._items if (i.get("page") or 0) == self._page} | \
            {i["template"] for i in (self._preview if self._previewing else [])}

    def _tick(self):
        self.clockChanged.emit()
        needed = {source for t in self._templates() for source in NEEDS.get(t, [])}
        for item in self._all():
            if item["template"] == "xeneon-temperature-history":
                s = item["settings"].get("source")
                needed.add("cpuTemp" if s == "cpu" else "gpuTemp" if s == "gpu" else "devices")
        for name in needed:
            path, every = SOURCES[name]
            if self._ticks % every:
                continue
            if name in ("cpuTemp",):
                self._raw["cpuTemp"] = self.sensors.cpu_temperature()
            elif name == "cpuLoad":
                self._raw["cpuLoad"] = self.cpu_load.read()
            elif name in ("gpuTemp", "gpuLoad"):
                self.gpu.refresh()
            elif name == "memory":
                self._raw["memory"] = self.sensors.memory_usage()
            elif name == "storage":
                self._raw["storage"] = self.sensors.storage_usage()
            elif name == "storageTemp":
                self._raw["storageTemp"] = self.sensors.storage_temperatures()
            elif name == "media":
                self.media_player.preferred = next((i["settings"].get("player") or "" for i in self._all()
                                                    if i["template"] == "xeneon-media-player"), "")
                self.media_player.refresh()
            else:
                # Device sensors and batteries: still from OpenLinkHub
                self.api.get(path, self._store(name))
        self._tick_own(self._templates())
        if self._ticks % 2 == 0:
            self._sample_history()
        if self._ticks % 3 == 0:
            self._refresh_profiles()
        self._refresh_weather()
        self._rebuild()
        self._ticks += 1

    def _gpu_done(self):
        self._raw["gpuTemp"], self._raw["gpuLoad"] = self.gpu.temperature, self.gpu.load
        self._gpu_load_shown = steady(self._gpu_load_shown, running_average(self._gpu_loads, self.gpu.load))
        self._raw["gpuLoadAverage"] = self._gpu_load_shown
        self._rebuild()

    def _media_done(self):
        self._raw["media"] = self.media_player.playing
        self._rebuild()

    def _store(self, name):
        def done(ok, data, error):
            value = data.get("data") if ok and data.get("status") == 1 else None
            self._raw[name] = real_temperatures(value) if name == "devices" else value
            self._rebuild()
        return done

    def _rebuild(self):
        """Turns the raw API data into what each widget shows."""
        raw, out = self._raw, {}
        for item in self._all():
            s, t, key = item["settings"], item["template"], item["key"]
            if t in ("xeneon-cpu-temp", "xeneon-gpu-temp"):
                v = number(raw.get("cpuTemp" if t == "xeneon-cpu-temp" else "gpuTemp"))
                out[key] = {"value": to_unit(v, s.get("unit")) if v is not None else None}
            elif t in ("xeneon-cpu-load", "xeneon-gpu-load"):
                out[key] = {"value": number(raw.get("cpuLoad" if t == "xeneon-cpu-load" else "gpuLoadAverage"))}
            elif t in ("xeneon-device-temp", "xeneon-device-rpm"):
                out[key] = {"value": device_value(raw.get("devices"), s, t == "xeneon-device-temp")}
            elif t == "xeneon-cooling-overview":
                out[key] = {"rows": cooling_rows(raw.get("devices"), s)}
            elif t == "xeneon-memory":
                out[key] = memory_view(raw.get("memory"), int(number(s.get("fullAt")) or 0))
            elif t == "xeneon-storage":
                out[key] = {"rows": storage_rows(raw.get("storage"), s),
                            "temperatures": storage_temperatures(raw.get("storageTemp"), s)}
            elif t == "xeneon-battery-status":
                others, denied = raw.get("otherBatteries") or ({}, False)
                out[key] = {"rows": battery_rows(raw.get("systray"), s, others),
                            "message": self.tr("A Razer battery can't be read: join the group plugdev and log in again")
                            if denied else ""}
            elif t == "xeneon-media-player":
                out[key] = media_view(raw.get("media"))
            elif t == "xeneon-temperature-history":
                out[key] = self._history_view(item)
            elif t == "xeneon-weather":
                out[key] = self._raw.get("weather:" + key) or {"available": False}
            elif t == "xeneon-profile-shortcuts":
                out[key] = self._profiles.get(s.get("deviceId") or "", {"profiles": [], "available": False})
            elif t == "xeneon-network":
                out[key] = network_view(self._net_history.get(key, []), s)
            elif t == "xeneon-power":
                out[key] = power_view(raw.get("power"), self._power_history, s)
            elif t == "xeneon-gpu-details":
                out[key] = gpu_details_view(raw.get("gpuTemp"), raw.get("gpuLoad"), getattr(self.gpu, "details", {}), s)
            elif t == "xeneon-processes":
                out[key] = processes_view(raw.get("processes:" + key), s)
            elif t == "xeneon-system":
                out[key] = system_view(raw.get("system"))
            elif t in ("xeneon-homeassistant", "xeneon-ha-buttons"):
                out[key] = self._home_assistant_view(s)
            elif t in FULL_DEVICE_TEMPLATES and "fullDevices" not in raw:
                # Not read yet: say nothing while OpenLinkHub may still be connecting
                out[key] = {"available": False, "reason": "noOpenLinkHub" if self._ticks > 10 else "loading"}
            elif t == "xeneon-rgb-effects":
                out[key] = rgb_effects_view(raw["rgbDevices"], s, self._rgb_chosen)
            elif t == "xeneon-rgb-brightness":
                out[key] = views.brightness_view(raw["fullDevices"], self._brightness_chosen)
            elif t == "xeneon-headset":
                out[key] = views.headset_widget_view(raw["fullDevices"], s)
            elif t == "xeneon-quiet-mode":
                out[key] = views.quiet_view(raw["fullDevices"], s)
            elif t == "xeneon-firmware":
                out[key] = views.firmware_view(raw["fullDevices"])
            elif t in ("xeneon-fan-grid", "xeneon-sensors") and self.backend.connected and "devices" not in raw:
                out[key] = {"available": False, "reason": "loading"}
            elif t == "xeneon-fan-grid":
                out[key] = views.fan_grid_view(raw.get("devices") if self.backend.connected else None, s)
            elif t == "xeneon-sensors":
                out[key] = views.sensors_view(raw.get("devices") if self.backend.connected else None, s, to_unit)
            elif t == "xeneon-cpu-cores":
                out[key] = views.cores_view(raw.get("cpuCores"))
            elif t == "xeneon-cpu-clocks":
                out[key] = views.clocks_view(raw.get("cpuClocks"))
            elif t == "xeneon-cpu-power":
                out[key] = system.cpu_power_view(raw.get("cpuPower"), self._power_history)
            elif t == "xeneon-disk-health":
                out[key] = system.disk_health_view(raw["diskHealth"]) if "diskHealth" in raw \
                    else {"available": False, "reason": "loading"}
            elif t == "xeneon-disk-activity":
                out[key] = system.disk_activity_view(raw.get("diskActivity"), self._disk_models, s.get("disks") or "")
            elif t == "xeneon-swap":
                out[key] = system.swap_view(raw.get("swap"))
            elif t == "xeneon-services":
                out[key] = system.services_view(raw[key + ":services"]) if key + ":services" in raw \
                    else {"available": False, "reason": "loading"}
            elif t in ("xeneon-updates", "xeneon-containers", "xeneon-journal") and t not in raw:
                out[key] = {"available": False, "reason": "loading"}
            elif t == "xeneon-updates":
                out[key] = dict(host.updates_view(raw[t]), checked=self._updates_checked,
                                every=int(s.get("checkHours") or 6))
            elif t == "xeneon-containers":
                out[key] = host.containers_view(raw[t], bool(s.get("runningOnly")))
            elif t == "xeneon-journal":
                out[key] = host.journal_view(raw[t], int(s.get("hours") or 1), hide=desktop.name_set(s.get("hide")))
            elif t in ("xeneon-logins", "xeneon-kernel", "xeneon-steam") and t not in raw:
                out[key] = {"available": False, "reason": "loading"}
            elif t == "xeneon-logins":
                out[key] = game.logins_view(raw[t], int(s.get("hours") or 24))
            elif t == "xeneon-kernel":
                out[key] = game.kernel_view(game.kernel_release(), raw[t])
            elif t == "xeneon-steam":
                out[key] = game.steam_view(raw[t])
            elif t in ("xeneon-fps", "xeneon-frametime"):
                found = raw.get("mangohud")
                out[key] = game.fps_view(found, max(10, int(s.get("seconds") or 60) * 10)) if t == "xeneon-fps" \
                    else game.frametime_view(found)
            elif t == "xeneon-steam-launcher":
                out[key] = play.launcher_view(game.steam_root(), max(1, min(20, int(s.get("count") or 6))))
            elif t == "xeneon-steam-friends":
                out[key] = play.friends_view(raw.get(t), s.get("show") or "all")
            elif t == "xeneon-power-profile":
                out[key] = play.profile_view(raw[t]) if t in raw else {"available": False, "reason": "loading"}
            elif t == "xeneon-game-mode":
                out[key] = play.game_mode_view(self._game_mode is not None, self._dnd_present(),
                                               raw.get("xeneon-power-profile"), s)
            elif t == "xeneon-recorder":
                obs = self._obs
                out[key] = play.recorder_view(bool(obs and obs.ready), obs.error if obs else "",
                                              bool(obs and obs.recording), bool(obs and obs.replay),
                                              bool(raw.get("gsr")))
            elif t == "xeneon-ping":
                out[key] = online.ping_view(raw.get(key + ":ping"))
            elif t == "xeneon-discord":
                out[key] = online.discord_view(raw.get(t))
            elif t == "xeneon-twitch":
                out[key] = online.twitch_view(raw.get(key + ":twitch"))
            elif t == "xeneon-achievements":
                out[key] = online.achievements_view(raw.get(t))
            elif t == "xeneon-release":
                out[key] = online.countdown_view(s, raw.get(key + ":release"))
            elif t == "xeneon-wishlist":
                out[key] = desk.wishlist_view(raw.get(key + ":wishlist"), int(s.get("minDiscount") or 1),
                                                   max_price=float(number(s.get("maxPrice")) or 0))
            elif t == "xeneon-controllers":
                out[key] = desk.controllers_view(raw.get("controllers") or [])
            elif t == "xeneon-tasks":
                entity = (s.get("listEntity") or "").strip()
                if entity:
                    found = raw.get(key + ":tasks")
                    out[key] = desk.tasks_view(*(found if found else (None, entity)), hide_done=bool(s.get("hideDone")))
                else:
                    out[key] = desk.tasks_view(self._local_tasks.items(), "local", hide_done=bool(s.get("hideDone")))
            elif t == "xeneon-pomodoro":
                out[key] = self._pomodoro.view(s)
            elif t == "xeneon-timers":
                out[key] = self._clocks.view(desk.minute_list(s.get("presets")))
            elif t == "xeneon-notes":
                out[key] = {"available": True, "text": self._notes.text(key)}
            elif t == "xeneon-clipboard":
                out[key] = notes.clipboard_view(self._clip_items, self._clipboard_source().source,
                                                int(s.get("count") or 10))
            elif t == "xeneon-appointment":
                found = raw.get(key + ":calendar")     # (events, error) once read
                out[key] = notes.appointment_view(found[0] if found else None, datetime.now().astimezone(),
                                                  found[1] if found else "")
            elif t == "xeneon-mail":
                out[key] = notes.mail_view(raw.get(key + ":mail"))
            elif t == "xeneon-world-clocks":
                out[key] = notes.clocks_view(notes.zone_list(s.get("zones")), seconds=bool(s.get("showSeconds")),
                                                 twelve=s.get("hourFormat") == "12")
            elif t == "xeneon-date-week":
                out[key] = launch.date_view()
            elif t == "xeneon-countdown":
                out[key] = launch.countdown_view(s)
            elif t == "xeneon-timeline":
                found = raw.get(key + ":calendar")
                first, last = int(s.get("firstHour") or 8), int(s.get("lastHour") or 20)
                out[key] = launch.timeline_view(found[0] if found else None, datetime.now().astimezone(),
                                                min(first, last - 1), max(last, first + 1), found[1] if found else "")
            elif t == "xeneon-shortcuts":
                out[key] = launch.buttons_view(launch.parse_buttons(s.get("buttons")), self._key_tool)
            elif t == "xeneon-launcher":
                apps, missing = raw.get(key + ":apps") or ([], [])
                out[key] = launch.launcher_view(apps, missing)
            elif t in HA_VIEWS:
                out[key] = self._ha_widget(t, key, s)
            elif t == "xeneon-news":
                out[key] = info.news_view(s, raw.get(key + ":news"))
            elif t == "xeneon-prices":
                out[key] = info.prices_view(s, raw.get(key + ":prices"))
            elif t == "xeneon-air":
                out[key] = around.air_view(raw.get(key + ":air")) if self._rain_place(s)[0] is not None \
                    else {"available": False, "reason": "notSet"}
            elif t == "xeneon-sun-moon":
                out[key] = around.sun_view(*self._rain_place(s), offset=self._place_offset(s))
            elif t == "xeneon-travel":
                ha = self.home_assistant
                entities = haw.entities(s.get("travelEntities"), count=4)
                states = [(e, ha.state(e)) for e in entities] if ha is not None and ha.configured else []
                out[key] = around.travel_view(s, raw.get(key + ":travel"), [(e, st) for e, st in states if st])
            elif t == "xeneon-departures":
                out[key] = around.departures_view(s, raw.get(key + ":departures"))
            elif t == "xeneon-daily":
                language = i18n.resolve(str(QSettings("Quartercore", "Quartercore").value("language", "system")))
                out[key] = daily.daily_view(s, language, own=raw.get(key + ":own"))
            elif t == "xeneon-web-page":
                out[key] = daily.page_view(s, True)
            elif t == "xeneon-photos":
                out[key] = around.photos_view(s, raw.get(key + ":photos"), self._photo_index.get(key, 0))
            elif t == "xeneon-rain":
                place = self._rain_place(s)
                out[key] = info.rain_view(raw.get(key + ":rain"), info.radar_region(s, *place),
                                          raw.get(key + ":radar") or "")
            elif t == "xeneon-external-ip":
                out[key] = homelab.external_view(raw.get("externalIp"), s)
            elif t == "xeneon-ping-monitor":
                out[key] = homelab.pings_view(homelab.parse_targets(s.get("targets")), raw.get(key + ":pings"))
            elif t == "xeneon-truenas":
                out[key] = homelab.truenas_view(s, raw.get(key + ":nas"))
            elif t == "xeneon-cameras":
                out[key] = homelab.cameras_view(s, raw.get(key + ":cameras"))
            elif t == "xeneon-doorbell":
                bell = self._doorbells.get(key)
                out[key] = homelab.doorbell_view(s, self._ha_login() is not None, bell.rang_at if bell else 0,
                                                 key + "/bell" if raw.get(key + ":image") else "")
            elif t == "xeneon-mic-level":
                out[key] = net.mic_view(self._mic.present, raw.get("audio"), s.get("microphone") or "")
            elif t == "xeneon-speedtest":
                out[key] = self._speed().view()
            elif t == "xeneon-network-devices":
                out[key] = net.neighbours_view(raw.get("neighbours"), s)
            elif t == "xeneon-connection":
                out[key] = net.connection_view(raw.get("connection"))
            elif t == "xeneon-vpn":
                out[key] = net.vpn_view(raw.get("vpn"))
            elif t == "xeneon-spectrum":
                out[key] = {"available": self._capture.present}
            elif t == "xeneon-lyrics":
                found = raw.get("lyrics") or (None, None, None)
                playing = raw.get("media")
                same = found[0] == mediaw.track_key(playing)
                out[key] = mediaw.lyrics_view(playing, found[1] if same else None, found[2] if same else None)
            elif t == "xeneon-spotify":
                out[key] = mediaw.spotify_view(s, "org.mpris.MediaPlayer2.spotify" in (raw.get("mprisPlayers") or []))
            elif t == "xeneon-radio":
                out[key] = mediaw.radio_view(s, self._player_state())
            elif t == "xeneon-podcasts":
                out[key] = mediaw.podcasts_view(s, raw.get(key + ":feeds"), self._stream().progress,
                                                self._player_state())
            elif t == "xeneon-windows":
                windows = self._windows_source()
                out[key] = desktop.windows_view(windows.windows, windows.kind, int(s.get("count") or 8),
                                                     desktop.name_set(s.get("hide")))
            elif t == "xeneon-desktops":
                out[key] = desktop.desktops_view(raw.get(t), s.get("names") or "")
            elif t == "xeneon-volumes":
                out[key] = desktop.devices_view(raw.get("audio"), bool(s.get("showInputs")),
                                                s.get("outputs") or "", s.get("inputs") or "")
            elif t == "xeneon-app-volumes":
                out[key] = desktop.streams_view(raw.get("audio"), s.get("hideApps") or "")
            elif t == "xeneon-audio-output":
                out[key] = desktop.outputs_view(raw.get("audio"), s.get("outputs") or "")
            elif t == "xeneon-board-temps":
                out[key] = host.board_view(raw.get("boardTemps"), s, to_unit)
            elif t == "xeneon-voltages":
                out[key] = host.voltages_view(raw.get("voltages"))
            elif t == "xeneon-microphone":
                out[key] = views.microphone_view(raw.get("microphone:" + (s.get("microphone") or "")))
            elif t == "xeneon-battery-alert":
                others, _denied = raw.get("otherBatteries") or ({}, False)
                out[key] = views.battery_alert_view(battery_rows(raw.get("systray"), {}, others), s)
            elif t == "xeneon-energy":
                out[key] = energy_view(raw.get("power") is not None, self.energy.totals(), s)
            elif t == "xeneon-psu-rails":
                out[key] = rails_view(raw.get("power"))
            elif t == "xeneon-aio":
                out[key] = aio_view(find_aio(raw.get("devices"), s.get("deviceId") or ""), self._aio_history, s)
            elif t == "xeneon-fan-curve":
                profiles = raw.get("fanProfiles")
                name = s.get("profile") or ""
                profile = (profiles or {}).get(name)
                temperature = profile_temperature(
                    (profile or {}).get("sensor"), number(raw.get("cpuTemp")), number(raw.get("gpuTemp")),
                    raw.get("devices")) if profile else None
                view = fan_curve_view(profile, raw.get("fanGraph:" + name), temperature, s)
                if profiles is None:
                    view["reason"] = "noOpenLinkHub"
                out[key] = view
        self._data = out
        self.dataChanged.emit()

    # --- own widgets: network, power, GPU details, processes, system, Home Assistant ---

    def _tick_own(self, templates):
        items = self._all()
        for item in items:
            # Every network widget measures its own connection
            if item["template"] == "xeneon-network":
                s, key = item["settings"], item["key"]
                if key not in self._network:
                    self._network[key] = self._network_rate()
                rate = self._network[key].read(s.get("interface") or "")
                if rate is not None:
                    keep = max(10, int(s.get("historySeconds") or 60))
                    self._net_history[key] = (self._net_history.get(key, []) + [rate])[-keep:]
        if "xeneon-gpu-details" in templates and "gpu" not in {n for t in templates for n in NEEDS.get(t, [])}:
            self.gpu.refresh()
        if templates & PSU_TEMPLATES and self._ticks % 2 == 0:
            # The power widget's settings first: they also set how much history it keeps
            s = next((i["settings"] for i in items if i["template"] == "xeneon-power"), None) \
                or next(i["settings"] for i in items if i["template"] in PSU_TEMPLATES)
            serial = s.get("deviceId") or next((d["serial"] for d in self.backend.devices if d.get("page") == "psu"), "")
            if serial:
                self.api.get("/api/devices/" + serial, self._power_done(s))
        if self._ticks % 2 == 0:
            for item in items:
                if item["template"] == "xeneon-processes":
                    s = item["settings"]
                    self._raw["processes:" + item["key"]] = self._processes.read(
                        s.get("sortBy") or "cpu", int(s.get("count") or 5) + len(desktop.name_set(s.get("hide"))))
        if templates & {"xeneon-battery-status", "xeneon-battery-alert"} and self._ticks % 10 == 0:
            self._raw["otherBatteries"] = other_batteries()
        # Game mode needs the fans only when it sets a fan profile
        wants_fans = any(i["template"] == "xeneon-game-mode" and i["settings"].get("fanProfile") for i in items)
        if (templates & FULL_DEVICE_TEMPLATES or wants_fans) and (
                self._ticks % RGB_REFRESH == 0 or "fullDevices" not in self._raw):
            self._refresh_rgb()
        if "xeneon-cpu-power" in templates:
            reading = self._cpu_power.read()
            self._raw["cpuPower"] = reading
            if isinstance(reading, dict) and reading:
                s = next(i["settings"] for i in items if i["template"] == "xeneon-cpu-power")
                keep = max(10, int(s.get("historySeconds") or 60))
                self._power_history = (self._power_history + [round(reading["total"], 1)])[-keep:]
        if "xeneon-disk-activity" in templates:
            self._raw["diskActivity"] = self._disk_activity.read()
        if "xeneon-swap" in templates and self._ticks % 2 == 0:
            self._raw["swap"] = system.swap_info()
        if "xeneon-disk-health" in templates and (self._ticks % 300 == 0 or "diskHealth" not in self._raw):
            self._background("diskHealth", self._udisks.read)
        for item in items:
            name = item["key"] + ":services"
            if item["template"] == "xeneon-services" and (self._ticks % 5 == 0 or name not in self._raw):
                self._background(name, lambda u=system.parse_units(item["settings"].get("services")):
                                 self._services.read(u))
        every = 3600 * max(1, min(48, int(next((i["settings"] for i in items if i["template"] == "xeneon-updates"),
                                               {}).get("checkHours") or 6)))
        if "xeneon-updates" in templates and (self._ticks % every == 0 or "xeneon-updates" not in self._raw):
            def check():
                found = self._updates.read()
                self._updates_checked = datetime.now().strftime("%H:%M")
                return found
            self._background("xeneon-updates", check)
        if "xeneon-containers" in templates and (self._ticks % 10 == 0 or "xeneon-containers" not in self._raw):
            self._background("xeneon-containers", self._containers.read)
        if "xeneon-journal" in templates and (self._ticks % 60 == 0 or "xeneon-journal" not in self._raw):
            hours = max(1, min(48, int(next(i["settings"] for i in items
                                            if i["template"] == "xeneon-journal").get("hours") or 1)))
            self._background("xeneon-journal", lambda: self._journal.read(hours))
        if templates & {"xeneon-fps", "xeneon-frametime"}:
            folder = next(i["settings"].get("logFolder") for i in items
                          if i["template"] in ("xeneon-fps", "xeneon-frametime"))
            self._raw["mangohud"] = self._mangohud.read(os.path.expanduser(folder) if folder
                                                        else game.mangohud_folder())
        if "xeneon-steam-friends" in templates and (self._ticks % 60 == 0 or "xeneon-steam-friends" not in self._raw):
            s = next(i["settings"] for i in items if i["template"] == "xeneon-steam-friends")
            key, steam_id = (s.get("apiKey") or "").strip(), (s.get("steamId") or "").strip()
            self._background("xeneon-steam-friends",
                             lambda: self._friends.read(key, steam_id or play.own_steam_id(game.steam_root())))
        if templates & {"xeneon-power-profile", "xeneon-game-mode"} and (
                self._ticks % 10 == 0 or "xeneon-power-profile" not in self._raw):
            self._background("xeneon-power-profile", self._power_profiles.read)
        if "xeneon-recorder" in templates:
            if self._obs is None:
                self._obs = play.Obs(self)
                self._obs.changed.connect(self._rebuild)
            if self._ticks % 5 == 0 and not self._obs.ready:
                s = next(i["settings"] for i in items if i["template"] == "xeneon-recorder")
                self._obs.connect_to(s.get("obsUrl") or "ws://127.0.0.1:4455", s.get("obsPassword") or "")
            if self._ticks % 2 == 0:
                self._raw["gsr"] = play.screen_recorder_pids()
        elif self._obs is not None:
            self._obs.close()
        self._tick_online(items, templates)
        self._tick_desk(items, templates)
        self._tick_notes(items)
        self._tick_desktop(items, templates)
        self._tick_media(items, templates)
        if "xeneon-logins" in templates and (self._ticks % 60 == 0 or "xeneon-logins" not in self._raw):
            hours = max(1, min(168, int(next(i["settings"] for i in items
                                             if i["template"] == "xeneon-logins").get("hours") or 24)))
            self._background("xeneon-logins", lambda: self._logins.read(hours))
        if "xeneon-kernel" in templates and (self._ticks % 300 == 0 or "xeneon-kernel" not in self._raw):
            self._background("xeneon-kernel", game.gpu_drivers)
        if "xeneon-steam" in templates and (self._ticks % 5 == 0 or "xeneon-steam" not in self._raw):
            self._background("xeneon-steam", self._steam.read)
        if templates & {"xeneon-board-temps", "xeneon-voltages"} and self._ticks % 2 == 0:
            self._raw["boardTemps"] = host.board_temperatures()
            self._raw["voltages"] = host.voltages()
        if "xeneon-cpu-cores" in templates:
            self._raw["cpuCores"] = self._cpu_cores.read()
        if "xeneon-cpu-clocks" in templates:
            self._raw["cpuClocks"] = views.cpu_clocks()
        if "xeneon-microphone" in templates and self._ticks % 2 == 0:
            if self._microphone is None:
                self._microphone = views.Microphone()
            for device in {i["settings"].get("microphone") or "" for i in items if i["template"] == "xeneon-microphone"}:
                self._raw["microphone:" + device] = self._microphone.read(device)
        if "xeneon-aio" in templates and self._ticks % 2 == 0:
            s = next(i["settings"] for i in items if i["template"] == "xeneon-aio")
            aio = find_aio(self._raw.get("devices"), s.get("deviceId") or "")
            if aio is not None:
                keep = max(1, int(s.get("historyMinutes") or 10)) * 30      # one sample every 2 s
                self._aio_history = (self._aio_history + [aio[1]])[-keep:]
        if "xeneon-fan-curve" in templates and self._ticks % FAN_CURVE_REFRESH == 0:
            self._refresh_fan_curves({i["settings"].get("profile") or "" for i in items
                                      if i["template"] == "xeneon-fan-curve"})
        if "xeneon-system" in templates and self._ticks % 5 == 0:
            self._raw["system"] = self._system_info()
        if templates & HOME_ASSISTANT_TEMPLATES and self.home_assistant is not None:
            every = min(max(2, int(i["settings"].get("refreshSeconds") or 5)) for i in items
                        if i["template"] in HOME_ASSISTANT_TEMPLATES)
            if time.time() - self._ha_at >= every:
                self._ha_at = time.time()
                self.home_assistant.refresh()

    def _tick_online(self, items, templates):
        """Widgets 59-63: each instance of ping, Twitch and the countdown has its own settings."""
        for item in items:
            t, s, key = item["template"], item["settings"], item["key"]
            if t == "xeneon-ping" and (self._ticks % 5 == 0 or key + ":ping" not in self._raw):
                ping = self._pings.setdefault(key, online.Ping())
                host, port = s.get("host") or "", int(s.get("port") or 0)
                self._background(key + ":ping", lambda p=ping, h=host, n=port: p.read(h, n))
            elif t == "xeneon-twitch" and (self._ticks % 120 == 0 or key + ":twitch" not in self._raw):
                args = ((s.get("clientId") or "").strip(), (s.get("clientSecret") or "").strip(), s.get("channels") or "")
                self._background(key + ":twitch", lambda a=args: self._twitch.read(*a))
            elif t == "xeneon-release" and (self._ticks % 3600 == 0 or key + ":release" not in self._raw):
                app = (s.get("appId") or "").strip()
                if app.isdigit():
                    self._background(key + ":release", lambda a=int(app): self._steam_store.read(a))
                else:
                    self._raw[key + ":release"] = None
        if "xeneon-discord" in templates and self._ticks % 3 == 0:
            s = next(i["settings"] for i in items if i["template"] == "xeneon-discord")
            args = ((s.get("clientId") or "").strip(), (s.get("clientSecret") or "").strip())
            self._background("xeneon-discord", lambda: self._discord.read(*args))
        elif "xeneon-discord" not in templates and self._discord.conn is not None:
            self._discord.close()
        if "xeneon-achievements" in templates and (self._ticks % 300 == 0 or "xeneon-achievements" not in self._raw):
            s = next(i["settings"] for i in items if i["template"] == "xeneon-achievements")
            key, steam_id = (s.get("apiKey") or "").strip(), (s.get("steamId") or "").strip()

            def read():
                game_now = self._steam.read()
                return self._achievements.read(key, steam_id or play.own_steam_id(game.steam_root()),
                                               (game_now or {}).get("app"), (game_now or {}).get("name", ""))
            self._background("xeneon-achievements", read)

    def _tick_desk(self, items, templates):
        """Widgets 64-68."""
        for item in items:
            t, s, key = item["template"], item["settings"], item["key"]
            if t == "xeneon-wishlist" and (self._ticks % 3600 == 0 or key + ":wishlist" not in self._raw):
                steam_id = (s.get("steamId") or "").strip()
                country = (QLocale.system().name().split("_") + ["US"])[1]
                self._background(key + ":wishlist", lambda i=steam_id, c=country: self._wishlist.read(
                    i or play.own_steam_id(game.steam_root()), c))
            elif t == "xeneon-tasks" and (s.get("listEntity") or "").strip() and (
                    self._ticks % 15 == 0 or key + ":tasks" not in self._raw):
                self._read_ha_tasks(key, s["listEntity"].strip())
            elif t == "xeneon-pomodoro":
                ended = self._pomodoro.tick(s)
                if ended:
                    desk.desktop_notify(self.tr("Pomodoro"), self.tr("Time for a break") if ended == "work"
                                        else self.tr("Back to work"))
        if "xeneon-controllers" in templates and (self._ticks % 5 == 0 or "controllers" not in self._raw):
            self._raw["controllers"] = desk.controllers()
        if "xeneon-timers" in templates:
            for timer in self._clocks.tick():
                desk.desktop_notify(self.tr("Timer"), self.tr("%1 minutes are over").replace(
                    "%1", "%g" % timer["minutes"]))

    def _tick_notes(self, items):
        """Widgets 70-72 and 76-78: the calendars every 10 minutes, the mailbox every 2, the apps every minute."""
        for item in items:
            t, s, key = item["template"], item["settings"], item["key"]
            if t == "xeneon-launcher" and (self._ticks % 60 == 0 or key + ":apps" not in self._raw):
                self._background(key + ":apps", lambda a=s.get("apps") or "": self._find_apps(a))
            elif t == "xeneon-shortcuts" and self._ticks % 30 == 0:
                self._key_tool = launch.key_tool()      # ydotoold may have started since
            if t in ("xeneon-appointment", "xeneon-timeline") and (
                    self._ticks % 600 == 0 or key + ":calendar" not in self._raw):
                entity, url = (s.get("calendarEntity") or "").strip(), (s.get("icsUrl") or "").strip()
                if entity:
                    self._read_ha_calendar(key, entity)
                else:
                    self._background(key + ":calendar", lambda u=url: self._read_ics(u))
            elif t == "xeneon-clipboard" and self._ticks % 2 == 0:
                self._clip_items = self._clipboard_source().items()
            elif t == "xeneon-mail" and (self._ticks % 120 == 0 or key + ":mail" not in self._raw):
                account = ((s.get("imapHost") or "").strip(), int(s.get("imapPort") or 993),
                           (s.get("imapUser") or "").strip(), s.get("imapPassword") or "",
                           (s.get("folder") or "INBOX").strip())
                self._background(key + ":mail", lambda a=account: self._mailbox.read(*a))

    # --- widgets 84-88 ---

    spectrumChanged = Signal()

    @Property("QVariantList", notify=spectrumChanged)
    def spectrum(self):
        return self._spectrum

    def _spectrum_bars(self):
        return max((int(i["settings"].get("bars") or 32) for i in self._all() if i["template"] == "xeneon-spectrum"),
                   default=0)

    micLevelChanged = Signal()

    @Property("QVariantMap", notify=micLevelChanged)
    def micLevel(self):
        return self._mic_level

    def _spectrum_frame(self):
        """20 times a second while the spectrum or the microphone level is shown."""
        templates = self._shown_templates()
        bars = self._spectrum_bars() if "xeneon-spectrum" in templates else 0
        live = self.tick_timer.isActive()
        if not bars or not live:
            self._capture.stop()
        if "xeneon-mic-level" not in templates or not live:
            self._mic.stop()
        if not self._capture.running and not self._mic.running:
            self.spectrum_timer.stop()
            return
        if self._capture.running:
            self._spectrum = self._capture.bars(min(64, max(4, bars)))
            self.spectrumChanged.emit()
        if self._mic.running:
            self._mic_level = self._mic.level()
            self.micLevelChanged.emit()

    def _stream(self):
        if self._player is None:
            self._player = mediaw.Player(self)
        return self._player

    def _player_state(self):
        return self._stream().state()

    def _tick_media(self, items, templates):
        """Widgets 84-88: spectrum capture, lyrics of the song now, Spotify present, podcast feeds."""
        shown = self._shown_templates()
        if "xeneon-spectrum" in shown and self._capture.present:
            self._capture.start()
            if not self.spectrum_timer.isActive():
                self.spectrum_timer.start()
        elif self._capture.running:
            self._capture.stop()
        if "xeneon-mic-level" in shown:
            self._mic.use(next(i["settings"].get("microphone") or "" for i in items if i["template"] == "xeneon-mic-level"))
        if "xeneon-mic-level" in shown and self._mic.present:
            self._mic.start()
            if not self.spectrum_timer.isActive():
                self.spectrum_timer.start()
        elif self._mic.running:
            self._mic.stop()
        self._tick_net(templates)
        self._tick_homelab(items, templates)
        self._tick_ha(items)
        if templates & INFO_TEMPLATES:
            self._tick_info(items)
        if "xeneon-lyrics" in templates:
            track = mediaw.track_key(self._raw.get("media"))
            if track and (self._raw.get("lyrics") or (None,))[0] != track and "lyrics" not in self._busy:
                def read(track=track):
                    try:
                        return track, mediaw.fetch_lyrics(track), None
                    except Exception as error:      # offline: try again in a minute
                        return track, None, str(error) or "error"
                self._background("lyrics", read)
            elif track and (self._raw.get("lyrics") or (None, None, None))[2] and self._ticks % 60 == 0:
                self._raw.pop("lyrics", None)
        if "xeneon-spotify" in templates and self._ticks % 5 == 0:
            self._raw["mprisPlayers"] = self.media_player.players()
        for item in items:
            if item["template"] != "xeneon-podcasts":
                continue
            key, s = item["key"], item["settings"]
            urls = mediaw.feed_urls(s.get("feeds"))
            wanted = (tuple(urls), int(s.get("count") or 6))
            if urls and (self._raw.get(item["key"] + ":feedsFor") != wanted or self._ticks % 1800 == 0):
                self._raw[key + ":feedsFor"] = wanted
                self._background(key + ":feeds", lambda w=wanted: mediaw.fetch_feeds(list(w[0]), max(w[1], 10)))
        if self._player is not None and self._player.kind == "podcast":
            self._player.remember(every=15)

    @Slot(str, str)
    def playStream(self, kind, url):
        if kind in ("radio", "podcast") and not self._stream().play(kind, url):
            self.backend.notify.emit(self.tr("This stream can't be played"), False)
        self._rebuild()

    @Slot()
    def stopStream(self):
        self._stream().stop()
        self._rebuild()

    @Slot(int)
    def seekStream(self, seconds):
        self._stream().seek(seconds)
        self._rebuild()

    @Slot(int)
    def setStreamVolume(self, percent):
        self._stream().set_volume(percent)
        self._rebuild()

    @Slot(str, int)
    def openSpotify(self, key, index):
        item = next((i for i in self._all() if i["key"] == key), None)
        buttons = mediaw.parse_named(item["settings"].get("playlists"), mediaw.spotify_uri) if item else []
        if not 0 <= index < len(buttons) or not buttons[index]["ok"]:
            return
        uri = buttons[index]["value"]
        from PySide6.QtDBus import QDBusConnection, QDBusInterface
        spotify = QDBusInterface("org.mpris.MediaPlayer2.spotify", "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player",
                                 QDBusConnection.sessionBus())
        if spotify.isValid():
            spotify.call("OpenUri", uri)
        elif not QDesktopServices.openUrl(QUrl(uri)):
            QDesktopServices.openUrl(QUrl(mediaw.spotify_web(uri)))

    def _speed(self):
        if self._speedtest is None:
            self._speedtest = net.SpeedTest()
        return self._speedtest

    def _tick_net(self, templates):
        if "xeneon-network-devices" in templates and (self._ticks % 10 == 0 or "neighbours" not in self._raw):
            self._background("neighbours", self._neighbours.read)
        if "xeneon-connection" in templates and (self._ticks % 5 == 0 or "connection" not in self._raw):
            self._background("connection", self._connection.read)
        if "xeneon-vpn" in templates and (self._ticks % 5 == 0 or "vpn" not in self._raw):
            self._background("vpn", self._vpn.read)

    def _ha_widget(self, t, key, s):
        ha = self.home_assistant
        configured = ha is not None and ha.configured
        state = ha.state if ha is not None else (lambda entity: None)
        states = ha.states() if ha is not None else {}
        if t == "xeneon-ha-energy":
            return haw.energy_view(s, state, configured)
        if t == "xeneon-thermostat":
            return haw.thermostat_view(s, state, configured)
        if t == "xeneon-ha-rooms":
            return haw.rooms_view(s, self._raw.get(key + ":rooms"), state, configured)
        if t == "xeneon-ha-scenes":
            return haw.scenes_view(s, states, configured)
        if t == "xeneon-appliances":
            view = haw.appliances_view(s, states, configured)
            self._appliances_done(key, s, view)
            return view
        if t == "xeneon-parcels":
            return haw.parcels_view(s, states, configured)
        return haw.presence_view(s, states, configured, self._raw.get("presencePictures") or {})

    def _tick_ha(self, items):
        """Widgets 99-103: the rooms every 5 minutes, the pictures of people every 10."""
        ha = self.home_assistant
        if ha is None or not ha.configured:
            return
        for item in items:
            key = item["key"]
            if item["template"] == "xeneon-ha-rooms" and (self._ticks % 300 == 0 or key + ":rooms" not in self._raw) \
                    and key + ":rooms" not in self._busy:
                self._busy.add(key + ":rooms")

                def done(text, error, key=key):
                    self._busy.discard(key + ":rooms")
                    rooms = haw.parse_rooms(text) if not error else None
                    self._raw[key + ":rooms"] = rooms if rooms is not None else []
                    self._rebuild()
                ha.template(haw.ROOMS_TEMPLATE, done)
        if any(i["template"] == "xeneon-presence" for i in items) and \
                (self._ticks % 600 == 0 or "presencePictures" not in self._raw):
            login = (ha.settings.haUrl.strip().rstrip("/"), ha.settings.haToken.strip())
            paths = {e: haw.picture_path(s) for e, s in ha.states().items() if e.startswith("person.")}

            def read(login=login, paths=paths):
                pictures = {}
                for entity, path in paths.items():
                    if not path:
                        continue
                    try:
                        data, kind = homelab._get(login[0] + path, {"Authorization": "Bearer " + login[1]})
                        if kind.startswith("image/"):
                            homelab.SNAPSHOTS.put("presence/" + entity, data)
                            pictures[entity] = "presence/" + entity
                    except Exception:
                        pass
                return pictures
            if paths:
                self._background("presencePictures", read)

    @Slot(str, float)
    def haSetTemperature(self, entity, value):
        found = haw.thermostat_view({"climateEntity": entity}, self.home_assistant.state, True) \
            if self.home_assistant is not None else {}
        if found.get("available"):
            target = haw.clamp_target(value, found["min"], found["max"], found["step"])
            self.home_assistant.call("climate", "set_temperature", {"entity_id": entity, "temperature": target})

    @Slot(str, str)
    def haSetMode(self, entity, mode):
        found = haw.thermostat_view({"climateEntity": entity}, self.home_assistant.state, True) \
            if self.home_assistant is not None else {}
        if found.get("available") and mode in found["modes"]:
            self.home_assistant.call("climate", "set_hvac_mode", {"entity_id": entity, "hvac_mode": mode})

    @Slot(str, int)
    def haToggleRoom(self, key, index):
        view = (self._data.get(key) or {})
        rooms = view.get("rooms") or []
        if self.home_assistant is None or not 0 <= index < len(rooms):
            return
        room = rooms[index]
        self.home_assistant.call("light", "turn_off" if room["on"] else "turn_on", {"entity_id": room["lights"]})

    @Slot(str)
    def haRunScene(self, entity):
        if self.home_assistant is not None and entity.split(".")[0] in ("scene", "script") and \
                haw.ENTITY.fullmatch(entity):
            self.home_assistant.call(entity.split(".")[0], "turn_on", {"entity_id": entity})

    def _appliances_done(self, key, settings, view):
        """A message when a machine that was running is done (only once per run)."""
        running = {a["entity"] for a in view.get("appliances") or [] if a["running"]}
        before = self._appliances_running.get(key)
        self._appliances_running[key] = running
        if before is None or not settings.get("notifyDone", True):
            return
        for a in view.get("appliances") or []:
            if a["entity"] in before and not a["running"]:
                self.backend.notify.emit(self.tr("%1 is done").replace("%1", a["name"]), True)

    def _rain_place(self, settings):
        """(latitude, longitude) of the rain widget: the weather widget's place when asked and there is one."""
        if settings.get("sameAsWeather", True):
            for item in self._all():
                s = item.get("settings") or {}
                if item.get("template") == "xeneon-weather" and s.get("latitude") is not None \
                        and s.get("longitude") is not None:
                    return float(s["latitude"]), float(s["longitude"])
        try:
            return float(settings.get("latitude")), float(settings.get("longitude"))
        except (TypeError, ValueError):
            return None, None

    def _place_offset(self, settings):
        """Seconds east of UTC at the widget's place: the weather widget's (Open-Meteo says it), else a
        guess from the longitude when the place is far from this computer's own time zone."""
        if settings.get("sameAsWeather", True):
            for item in self._all():
                if item.get("template") == "xeneon-weather":
                    offset = (self._raw.get("weather:" + item["key"]) or {}).get("utcOffset")
                    if offset is not None:
                        return offset
        latitude, longitude = self._rain_place(settings)
        here = datetime.now().astimezone().utcoffset().total_seconds()
        if longitude is not None and abs(longitude * 240 - here) > 2 * 3600:
            return round(longitude / 15) * 3600
        return here

    def _tick_info(self, items):
        """Widgets 106-108: the news feed, prices and rain, each on its own interval."""
        for item in items:
            t, s, key = item["template"], item["settings"], item["key"]
            if t == "xeneon-news" and info.feed_url(s.get("feedUrl")):
                every = 60 * max(5, int(s.get("refreshMinutes") or 15))
                if self._ticks % every == 0 or key + ":news" not in self._raw:
                    def read(urls=info.feed_urls(s["feedUrl"]), count=max(1, min(12, int(s.get("count") or 6))),
                             before=self._raw.get(key + ":news") or {}):
                        try:
                            return info.fetch_feeds(urls, count)
                        except Exception:
                            return dict(before, error=True)
                    self._background(key + ":news", read)
            elif t == "xeneon-prices":
                every = 60 * max(2, int(s.get("refreshMinutes") or 5))
                if self._ticks % every == 0 or key + ":prices" not in self._raw:
                    def read(st=dict(s), before=self._raw.get(key + ":prices") or {}):
                        try:
                            return info.fetch_prices(st)
                        except Exception:
                            return dict(before, error=True)
                    self._background(key + ":prices", read)
            elif t == "xeneon-air":
                latitude, longitude = self._rain_place(s)
                if latitude is not None and (self._ticks % 1800 == 0 or key + ":air" not in self._raw):
                    def read(where=(latitude, longitude), before=self._raw.get(key + ":air") or {}):
                        try:
                            return {"current": around.fetch_air(*where)}
                        except Exception:
                            return dict(before, error=True)
                    self._background(key + ":air", read)
            elif t == "xeneon-travel":
                every = 60 * max(5, int(s.get("refreshMinutes") or 10))
                routes = around.parse_routes(s.get("routes"))
                if routes and (self._ticks % every == 0 or key + ":travel" not in self._raw):
                    def read(routes=routes, before=self._raw.get(key + ":travel") or {}):
                        out = {}
                        for r in routes:
                            k = r["from"] + ">" + r["to"]
                            try:
                                ends = [self._places.get(p) or self._places.setdefault(p, around.geocode(p))
                                        for p in (r["from"], r["to"])]
                                out[k] = around.fetch_route(*ends) if all(ends) else {"missing": True}
                            except Exception:
                                out[k] = before.get(k) or {"missing": True}
                            out[k] = out[k] or {"missing": True}
                        return out
                    self._background(key + ":travel", read)
            elif t == "xeneon-departures" and (s.get("stop") or "").strip():
                if self._ticks % 60 == 0 or key + ":departures" not in self._raw:
                    def read(stop=s["stop"].strip(), count=int(s.get("count") or 6),
                             before=self._raw.get(key + ":departures") or {}):
                        try:
                            if stop not in self._stops:
                                self._stops[stop] = around.find_stop(stop)
                            found = self._stops[stop]
                            if not found:
                                del self._stops[stop]
                                return {"noStop": True}
                            return {"stopName": found[1], "departures": around.fetch_departures(found[0], count)}
                        except Exception:
                            return dict(before, error=True)
                    self._background(key + ":departures", read)
            elif t == "xeneon-daily" and (s.get("ownFile") or "").strip():
                if self._ticks % 600 == 0 or key + ":own" not in self._raw:
                    self._background(key + ":own", lambda path=s["ownFile"]: daily.own_lines(path))
            elif t == "xeneon-photos":
                if self._ticks % 600 == 0 or key + ":photos" not in self._raw:
                    self._background(key + ":photos", lambda folder=around.photo_folder(s.get("folder")):
                                     around.scan_photos(folder))
                photos = self._raw.get(key + ":photos") or []
                if photos and self._ticks % max(3, int(s.get("seconds") or 15)) == 0:
                    self._photo_index[key] = around.next_photo(self._photo_index.get(key, 0), len(photos),
                                                               s.get("shuffle", True))
            elif t == "xeneon-rain":
                latitude, longitude = self._rain_place(s)
                if latitude is None:
                    continue
                region = info.radar_region(s, latitude, longitude)
                if self._ticks % 300 == 0 or key + ":rain" not in self._raw:
                    def read(base=self.weather_url, where=(latitude, longitude),
                             before=self._raw.get(key + ":rain") or {}):
                        try:
                            return {"slots": info.fetch_rain(base, *where)}
                        except Exception:
                            return dict(before, error=True)
                    self._background(key + ":rain", read)
                if region and (self._ticks % 300 == 0 or key + ":radar" not in self._raw):
                    def read_radar(k=key, region=region):
                        try:
                            homelab.SNAPSHOTS.put("radar/" + k, info.fetch_radar(region))
                            return "radar/%s?%d" % (k, int(time.time()))
                        except Exception:
                            return self._raw.get(k + ":radar") or ""
                    self._background(key + ":radar", read_radar)

    @Slot(str)
    def openLink(self, link):
        """A headline of the news widget, in the browser of the desktop (http and https only)."""
        if re.match(r"https?://", link or ""):
            QDesktopServices.openUrl(QUrl(link))

    def _ha_login(self):
        """(address, token, names) of Home Assistant for the camera readers, None when not set."""
        ha = self.home_assistant
        if ha is None or not ha.configured:
            return None
        names = {}
        for item in self._all():
            for entity in homelab.ha_cameras(item["settings"].get("cameraEntities") or item["settings"].get("cameraEntity")):
                names[entity] = ((ha.state(entity) or {}).get("attributes") or {}).get("friendly_name") or ""
        return ha.settings.haUrl.strip(), ha.settings.haToken.strip(), names

    def _tick_homelab(self, items, templates):
        """Widgets 94-98: external IP every 10 minutes, pings every 5 s, TrueNAS every 30 s, cameras."""
        if "xeneon-external-ip" in templates and (self._ticks % 600 == 0 or "externalIp" not in self._raw):
            before = (self._raw.get("externalIp") or {})

            def read(before=before):
                try:
                    found = homelab.fetch_external()
                except Exception:
                    return dict(before, error=True) if before.get("ip") else {"error": True}
                found["changedAt"] = before.get("changedAt", 0) if before.get("ip") in (None, found["ip"]) \
                    else time.time()
                return found
            self._background("externalIp", read)
        for item in items:
            t, s, key = item["template"], item["settings"], item["key"]
            if t == "xeneon-ping-monitor" and (self._ticks % 5 == 0 or key + ":pings" not in self._raw):
                monitor = self._ping_monitors.setdefault(key, homelab.PingMonitor())
                targets = homelab.parse_targets(s.get("targets"))
                self._background(key + ":pings", lambda m=monitor, ts=targets: m.read(ts))
            elif t == "xeneon-truenas" and s.get("url") and s.get("apiKey") and \
                    (self._ticks % 30 == 0 or key + ":nas" not in self._raw):
                url, api_key, verify = s["url"], s["apiKey"], not s.get("selfSigned")

                def read(url=url, api_key=api_key, verify=verify):
                    try:
                        return self._truenas.read(url, api_key, verify)
                    except Exception as error:
                        return {"error": homelab.truenas_error(error)}
                self._background(key + ":nas", read)
            elif t == "xeneon-cameras":
                every = max(2, int(s.get("refreshSeconds") or 10))
                if self._ticks % every == 0 or key + ":cameras" not in self._raw:
                    login = self._ha_login()
                    self._background(key + ":cameras", lambda k=key, st=dict(s), ha=login:
                                     homelab.read_cameras(k, st, ha))
            elif t == "xeneon-doorbell" and self.home_assistant is not None:
                bell = self._doorbells.setdefault(key, homelab.Doorbell())
                entity = (s.get("doorbellEntity") or "").strip()
                cameras = homelab.ha_cameras(s.get("cameraEntity"))
                login = self._ha_login()
                if bell.update(self.home_assistant.state(entity)):
                    self.backend.notify.emit(self.tr("Someone is at the door"), True)
                ringing = bell.rang_at and time.time() - bell.rang_at < int(s.get("showSeconds") or 90)
                if login and cameras and (ringing and self._ticks % 2 == 0 or key + ":image" not in self._raw):
                    def read(k=key, entity=cameras[0], ha=login):
                        try:
                            homelab.SNAPSHOTS.put(k + "/bell", homelab.ha_image(ha[0], ha[1], entity))
                            return True
                        except Exception:
                            return self._raw.get(k + ":image") or False
                    self._background(key + ":image", read)

    @Slot()
    def startSpeedTest(self):
        self._speed().start()
        self._rebuild()

    @Slot(str, bool)
    def toggleVpn(self, uuid, active):
        def change():
            self._vpn.toggle(uuid, active)
            return self._vpn.read()
        threading.Thread(target=lambda: self._raw.__setitem__("vpn", change()), daemon=True).start()

    AUDIO_TEMPLATES = {"xeneon-volumes", "xeneon-app-volumes", "xeneon-audio-output", "xeneon-mic-level"}

    def _tick_desktop(self, items, templates):
        """Widgets 79-83: windows every 3 seconds, desktops and audio every 2."""
        if "xeneon-windows" in templates and (self._ticks % 3 == 0 or self._windows is None):
            self._windows_source().refresh()
        elif "xeneon-windows" not in templates and self._windows is not None and self._ticks % 60 == 0:
            self._windows.close()
        if "xeneon-desktops" in templates and (self._ticks % 2 == 0 or "xeneon-desktops" not in self._raw):
            self._background("xeneon-desktops", self._desktops.read)
        if templates & self.AUDIO_TEMPLATES and (self._ticks % 2 == 0 or "audio" not in self._raw):
            self._read_audio(items, templates)

    def _read_audio(self, items=None, templates=None):
        items = items if items is not None else self._all()
        templates = templates if templates is not None else {i["template"] for i in items}
        inputs = any(i["template"] == "xeneon-mic-level" or (i["template"] == "xeneon-volumes"
                                                              and i["settings"].get("showInputs")) for i in items)
        streams = "xeneon-app-volumes" in templates
        self._background("audio", lambda: self._audio.read(inputs, streams))

    def _windows_source(self):
        if self._windows is None:
            self._windows = desktop.Windows(parent=self)
            self._windows.changed.connect(self._rebuild)
        return self._windows

    @Slot(str)
    def activateWindow(self, window_id):
        self._windows_source().activate(window_id)

    @Slot(str)
    def switchDesktop(self, desktop_id):
        def change():
            self._desktops.switch(desktop_id)
            return self._desktops.read()
        self._background("xeneon-desktops", change)

    def _audio_change(self, change):
        # Its own thread: a change must never be skipped because a reading is still busy
        items = self._all()
        inputs = any(i["template"] == "xeneon-mic-level" or (i["template"] == "xeneon-volumes"
                                                              and i["settings"].get("showInputs")) for i in items)
        streams = any(i["template"] == "xeneon-app-volumes" for i in items)

        def work():
            change()
            self._raw["audio"] = self._audio.read(inputs, streams)
        threading.Thread(target=work, daemon=True).start()

    @Slot(str, str, int)
    def setVolume(self, kind, name, percent):
        self._audio_change(lambda: self._audio.set_volume(kind, name, percent))

    @Slot(str, str)
    def toggleMute(self, kind, name):
        self._audio_change(lambda: self._audio.toggle_mute(kind, name))

    @Slot(str)
    def setDefaultOutput(self, name):
        self._audio_change(lambda: self._audio.set_default(name))

    @staticmethod
    def _find_apps(text):
        dirs = launch.application_dirs()
        names = [n for n in re.split(r"[,\s]+", text) if n][:16]
        found = [(n, launch.find_app(n, dirs)) for n in names]
        return [a for _, a in found if a], [n for n, a in found if not a]

    @Slot(str, int)
    def pressShortcut(self, key, index):
        """A tap on a shortcut button: a key combination, a KDE shortcut, a command or a link."""
        item = next((i for i in self._all() if i["key"] == key), None)
        buttons = launch.parse_buttons((item or {}).get("settings", {}).get("buttons"))
        if not 0 <= index < len(buttons):
            return
        button = buttons[index]
        kind, target = button["kind"], button["target"]
        done = False
        if kind == "keys":
            done = launch.start_detached(launch.key_command(self._key_tool, target))
        elif kind == "kde":
            component, _, name = target.partition("/")
            from PySide6.QtDBus import QDBusConnection, QDBusInterface
            interface = QDBusInterface("org.kde.kglobalaccel", "/component/" + component,
                                       "org.kde.kglobalaccel.Component", QDBusConnection.sessionBus())
            if interface.isValid():
                reply = interface.call("invokeShortcut", name)
                done = not reply.errorName()
        elif kind == "run":
            done = launch.start_detached(launch.split_command(target))
        elif kind == "open":
            done = QDesktopServices.openUrl(QUrl.fromUserInput(target))
        if not done:
            self.backend.notify.emit(self.tr("%1 didn't work").replace("%1", button["label"]), False)

    @Slot(str, str)
    def launchApp(self, key, app_id):
        app = next((a for a in (self._raw.get(key + ":apps") or ([], []))[0] if a["id"] == app_id), None)
        if app is None or not launch.start_detached(launch.launch_words(app)):
            self.backend.notify.emit(self.tr("%1 can't be started").replace("%1", app_id), False)

    def _read_ics(self, url):
        found = self._ics.read(url)
        return found.get("events"), found.get("error", "")

    def _read_ha_calendar(self, key, entity):
        ha = self.home_assistant
        if ha is None or not ha.configured:
            self._raw[key + ":calendar"] = (None, "noHa")
            return
        start = datetime.now(timezone.utc)
        end = start + timedelta(days=60)
        stamp = "%Y-%m-%dT%H:%M:%SZ"

        def done(items, error):
            self._raw[key + ":calendar"] = (None, "haError") if error else (notes.ha_events(items), "")
            self._rebuild()
        ha.calendar_events(entity, start.strftime(stamp), end.strftime(stamp), done)

    def _clipboard_source(self):
        if self._clipboard is None:
            self._clipboard = notes.Clipboard()
        return self._clipboard

    @Slot(int)
    def copyClip(self, index):
        """A tap on a clipboard entry: it goes back on the clipboard."""
        if 0 <= index < len(self._clip_items):
            self._clipboard_source().copy(self._clip_items[index])
            self.backend.notify.emit(self.tr("Copied"), True)

    @Slot(str, str)
    def saveNote(self, key, text):
        self._notes.save(key, text)

    def _read_ha_tasks(self, key, entity):
        ha = self.home_assistant
        if ha is None or not ha.configured:
            self._raw[key + ":tasks"] = (None, entity, "noHa")
            return

        def done(items, error):
            self._raw[key + ":tasks"] = (items, entity, "haError" if error else "")
            self._rebuild()
        ha.todo_items(entity, done)

    def _task_source(self, key):
        item = next((i for i in self._all() if i["key"] == key), None)
        return ((item or {}).get("settings") or {}).get("listEntity", "").strip()

    @Slot(str, str, bool)
    def toggleTask(self, key, uid, done):
        entity = self._task_source(key)
        if entity and self.home_assistant is not None:
            self.home_assistant.todo_change("update_item", {
                "entity_id": entity, "item": uid, "status": "needs_action" if done else "completed"},
                lambda: self._read_ha_tasks(key, entity))
        elif not entity:
            self._local_tasks.toggle(uid)
        self._rebuild()

    @Slot(str, str)
    def addTask(self, key, text):
        text = " ".join(str(text).split())[:200]
        if not text:
            return
        entity = self._task_source(key)
        if entity and self.home_assistant is not None:
            self.home_assistant.todo_change("add_item", {"entity_id": entity, "item": text},
                                            lambda: self._read_ha_tasks(key, entity))
        elif not entity:
            self._local_tasks.add(text)
        self._rebuild()

    @Slot(str, str)
    def removeTask(self, key, uid):
        entity = self._task_source(key)
        if entity and self.home_assistant is not None:
            self.home_assistant.todo_change("remove_item", {"entity_id": entity, "item": uid},
                                            lambda: self._read_ha_tasks(key, entity))
        elif not entity:
            self._local_tasks.remove(uid)
        self._rebuild()

    def _pomodoro_settings(self):
        item = next((i for i in self._all() if i["template"] == "xeneon-pomodoro"), None)
        return item["settings"] if item else {}

    @Slot()
    def pomodoroToggle(self):
        self._pomodoro.toggle(self._pomodoro_settings())
        self._rebuild()

    @Slot()
    def pomodoroSkip(self):
        self._pomodoro.skip(self._pomodoro_settings())
        self._rebuild()

    @Slot()
    def pomodoroReset(self):
        self._pomodoro.reset()
        self._rebuild()

    @Slot()
    def stopwatchToggle(self):
        self._clocks.toggle_stopwatch()
        self._rebuild()

    @Slot()
    def stopwatchLap(self):
        self._clocks.lap()
        self._rebuild()

    @Slot()
    def stopwatchReset(self):
        self._clocks.reset_stopwatch()
        self._rebuild()

    @Slot(float)
    def addTimer(self, minutes):
        self._clocks.add_timer(minutes)
        self._rebuild()

    @Slot(str)
    def removeTimer(self, timer_id):
        self._clocks.remove_timer(timer_id)
        self._rebuild()

    @Slot(bool, bool)
    def setDiscordVoice(self, mute, deaf):
        item = next((i for i in self._all() if i["template"] == "xeneon-discord"), None)
        if not item:
            return
        args = ((item["settings"].get("clientId") or "").strip(), (item["settings"].get("clientSecret") or "").strip())

        def change():
            self._discord.set_voice(*args, mute=mute, deaf=deaf)
            return self._discord.read(*args)
        self._background("xeneon-discord", change)

    @Slot(str)
    def openTwitch(self, login):
        if re.fullmatch(r"\w{1,25}", login or ""):
            QDesktopServices.openUrl(QUrl("https://www.twitch.tv/" + login))

    def _dnd_present(self):
        if self._dnd is None:
            self._dnd = play.DoNotDisturb()
        return self._dnd.present

    @Slot(int)
    def launchSteamGame(self, app):
        """A tap on a game: Steam starts it."""
        if int(app) > 0:
            QDesktopServices.openUrl(play.launch_url(app))

    @Slot(str)
    def setPowerProfile(self, profile):
        def change():
            self._power_profiles.set(profile)
            return self._power_profiles.read()
        self._background("xeneon-power-profile", change)

    @Slot()
    def toggleGameMode(self):
        """Game mode: notifications off, the performance power profile and, if chosen, a fan profile.
        A second tap puts everything back."""
        item = next((i for i in self._all() if i["template"] == "xeneon-game-mode"), None)
        s = item["settings"] if item else {}
        power = self._raw.get("xeneon-power-profile")
        fans = s.get("fanProfile") or ""
        if self._game_mode is None:
            self._dnd_present() and self._dnd.inhibit()
            self._game_mode = {"power": power["active"] if power else None}
            if power and "performance" in power["profiles"]:
                self.setPowerProfile("performance")
            target = fans
        else:
            self._dnd and self._dnd.release()
            previous, self._game_mode = self._game_mode, None
            if previous["power"]:
                self.setPowerProfile(previous["power"])
            target = s.get("normalProfile") or "Normal" if fans else ""
        if target:
            for serial in views.speed_hubs(self._raw.get("fullDevices"), target):
                self.backend.setHubSpeedProfile(serial, target)
        self._rebuild()

    @Slot()
    def toggleRecording(self):
        if self._obs and self._obs.ready:
            self._obs.request("ToggleRecord")

    @Slot()
    def saveReplay(self):
        if self._obs and self._obs.ready and self._obs.replay:
            self._obs.request("SaveReplayBuffer")
        elif play.save_screen_recorder_replay(play.screen_recorder_pids()):
            self.backend.notify.emit(self.tr("Replay saved"), True)

    def _background(self, key, read):
        """Runs a slow reader (D-Bus, systemctl) off the interface thread; the next tick shows the result."""
        if key in self._busy:
            return
        self._busy.add(key)

        def work():
            try:
                self._raw[key] = read()
            finally:
                self._busy.discard(key)
        threading.Thread(target=work, daemon=True).start()

    def _set_full_devices(self, devices):
        """Full device data, and the RGB effects derived from it; None without OpenLinkHub."""
        self._raw["fullDevices"] = devices
        if time.time() - self._brightness_at > 5:
            self._brightness_chosen = None      # the devices show the real value again
        self._raw["rgbDevices"] = None if devices is None else {
            s: r for s, r in ((s, rgb_device(d)) for s, d in devices.items()) if r is not None}

    def _refresh_rgb(self):
        """The full data of every device OpenLinkHub knows (effects, brightness, headset, fans)."""
        serials = [d["serial"] for d in self.backend.devices]
        if not self.backend.connected:
            if "fullDevices" in self._raw:
                self._set_full_devices(None)
            return
        if not serials and "fullDevices" not in self._raw:
            return      # the device list comes a moment after connecting
        found = {}
        waiting = set(serials)

        def one(serial):
            def done(ok, data, error):
                device = (data or {}).get("device") if ok else None
                if isinstance(device, dict):
                    found[serial] = device
                waiting.discard(serial)
                if not waiting:
                    self._set_full_devices(found)
                    self._rebuild()
            return done
        if not serials:
            self._set_full_devices({})
        for serial in serials:
            self.api.get("/api/devices/" + serial, one(serial))

    @Slot(str)
    def setRgbEffect(self, effect):
        """A tap on an effect: every device that has it, on all its RGB channels."""
        devices = self._raw.get("rgbDevices") or {}
        self._rgb_chosen = effect
        for serial, d in devices.items():
            if effect not in d["modes"]:
                continue
            if d["hub"]:
                self.backend.setHubRgbProfile(serial, effect)
            else:
                self.api.post("/api/color", {"deviceId": serial, "channelId": 0, "profile": effect},
                              lambda ok, data, error: ok or self.backend.notify.emit(
                                  str((data or {}).get("message") or error), False))
        self._rebuild()

    def _report(self, ok, data, error):
        if not ok:
            self.backend.notify.emit(str((data or {}).get("message") or error), False)

    def _refresh_soon(self):
        """Reads the devices again shortly after a change from the kiosk."""
        QTimer.singleShot(800, self._refresh_rgb)

    @Slot(int)
    def setAllBrightness(self, value):
        """The brightness slider: every device with a brightness."""
        value = max(0, min(100, int(value)))
        self._brightness_chosen = value
        self._brightness_at = time.time()
        for serial in views.brightness_devices(self._raw.get("fullDevices")):
            self.api.post("/api/brightness/gradual", {"deviceId": serial, "brightness": value}, self._report)
        self._rebuild()

    @Slot(str, bool)
    def setHeadsetSidetone(self, serial, on):
        self.api.post("/api/headset/sidetone", {"deviceId": serial, "sideTone": 1 if on else 0}, self._report)
        self._refresh_soon()

    @Slot(str, int)
    def setHeadsetSidetoneValue(self, serial, value):
        self.api.post("/api/headset/sidetoneValue", {"deviceId": serial, "sideToneValue": int(value)}, self._report)
        self._refresh_soon()

    @Slot(str, str)
    def setHeadsetProfile(self, serial, name):
        self.api.post("/api/userProfile/change", {"deviceId": serial, "userProfileName": name}, self._report)
        self._refresh_soon()

    @Slot(str)
    def toggleMicrophone(self, device=""):
        if self._microphone is not None:
            self._microphone.toggle(device)
            self._raw["microphone:" + device] = self._microphone.read(device)
            self._rebuild()

    @Slot()
    def toggleQuietMode(self):
        """All fans and pumps to the quiet profile, or back to the normal one."""
        item = next((i for i in self._all() if i["template"] == "xeneon-quiet-mode"), None)
        view = views.quiet_view(self._raw.get("fullDevices"), item["settings"] if item else {})
        if not view.get("available"):
            return
        target = view["normalProfile"] if view["quiet"] else view["quietProfile"]
        for serial in views.speed_hubs(self._raw.get("fullDevices"), target):
            self.backend.setHubSpeedProfile(serial, target)
        self._refresh_soon()

    def _refresh_fan_curves(self, names):
        """Temperature profiles and the curves of the chosen ones, from OpenLinkHub."""
        def listed(ok, data, error):
            profiles = (data or {}).get("data") if ok else None
            self._raw["fanProfiles"] = {k: v for k, v in profiles.items() if not v.get("Hidden")} \
                if isinstance(profiles, dict) else None
            self._rebuild()
        self.api.get("/api/temperatures/", listed)
        for name in names:
            if name:
                self.api.get("/api/temperatures/graph/" + name, self._fan_graph_done(name))

    def _fan_graph_done(self, name):
        def done(ok, data, error):
            graph = (data or {}).get("data") if ok else None
            self._raw["fanGraph:" + name] = graph if isinstance(graph, dict) else None
            self._rebuild()
        return done

    def _power_done(self, settings):
        def done(ok, data, error):
            from .backend import psu_view
            device = (data or {}).get("device") if ok else None
            view = psu_view(device) if device else None
            self._raw["power"] = view
            if view is not None:
                self.energy.add(view["power"])
                keep = max(1, int(settings.get("historyMinutes") or 5)) * 30      # one sample every 2 s
                self._power_history = (self._power_history + [view["power"]])[-keep:]
            self._rebuild()
        return done

    def _home_assistant_view(self, settings):
        from .homeassistant import tile, tile_specs
        ha = self.home_assistant
        if ha is None or not ha.configured:
            return {"available": False, "message": self.tr("Set the Home Assistant address and token in the settings"),
                    "tiles": []}
        entities = tile_specs(settings.get("entities"))
        if not entities:
            return {"available": False, "message": self.tr("Choose entities in the layout editor"), "tiles": []}
        return {"available": True, "message": ha.status,
                "tiles": [tile(t["entity"], ha.state(t["entity"]), t["status"],
                               ha.state(t["status"]) if t["status"] else None, t["rules"]) for t in entities]}

    @Slot(str)
    def activateEntity(self, entity_id):
        """A tap on a Home Assistant tile in the kiosk."""
        if self.home_assistant is not None:
            self.home_assistant.activate(entity_id)

    # --- temperature history ---

    def _sample_history(self):
        now = time.time()
        for item in self._all():
            if item["template"] != "xeneon-temperature-history":
                continue
            s = item["settings"]
            source = s.get("source")
            if source == "device":
                value = device_value(self._raw.get("devices"), s, True)
            else:
                value = number(self._raw.get("cpuTemp" if source == "cpu" else "gpuTemp"))
                value = to_unit(value, s.get("unit")) if value is not None else None
            samples = self._history.setdefault(item["key"], [])
            samples.append((now, value))
            window = max(1, int(s.get("historyMinutes") or 5)) * 60
            while samples and samples[0][0] < now - window:
                samples.pop(0)
        self._rebuild()

    def _history_view(self, item):
        s = item["settings"]
        samples = self._history.get(item["key"], [])
        values = [v for _, v in samples if v is not None]
        unit = s.get("unit") or "°C"
        last = samples[-1][1] if samples else None
        return {
            "value": "%.1f" % last if last is not None else "--", "unit": unit,
            "min": "%.1f %s" % (min(values), unit) if values else "--",
            "max": "%.1f %s" % (max(values), unit) if values else "--",
            "segments": history_path(samples, time.time(), max(1, int(s.get("historyMinutes") or 5)),
                                     int(s.get("max") or 100)),
        }

    # --- profile shortcuts ---

    def _refresh_profiles(self):
        for item in self._all():
            serial = item["settings"].get("deviceId") if item["template"] == "xeneon-profile-shortcuts" else ""
            if serial:
                self.api.get("/api/devices/" + serial, self._store_profiles(serial))

    def _store_profiles(self, serial):
        def done(ok, data, error):
            profiles = ((data or {}).get("device") or {}).get("userProfiles") or {} if ok else {}
            names = sorted(n for n in profiles if n.isascii() and n.isalnum())
            self._profiles[serial] = {"available": ok, "profiles": [
                {"name": n, "active": bool(profiles[n].get("Active"))} for n in names]}
            self._rebuild()
        return done

    @Slot(str, str)
    def changeProfile(self, serial, name):
        def done(ok, data, error):
            self.backend.notify.emit(str((data or {}).get("message") or error), ok)
            self._refresh_profiles()
        self.api.post("/api/userProfile/change", {"deviceId": serial, "userProfileName": name}, done)

    # --- media ---

    @Slot(str)
    def media(self, action):
        if action in MEDIA_ACTIONS:
            self.media_player.control(action)

    # --- weather ---

    def _refresh_weather(self):
        for item in self._all():
            if item["template"] != "xeneon-weather":
                continue
            s = item["settings"]
            interval = max(5, int(s.get("refreshInterval") or 10)) * 60
            if time.time() - self._weather_at.get(item["key"], 0) < interval:
                continue
            self._weather_at[item["key"]] = time.time()
            if s.get("latitude") is None or s.get("longitude") is None:
                continue
            url = QUrl(self.weather_url)
            query = QUrlQuery()
            for k, v in weather_query(s).items():
                query.addQueryItem(k, str(v))
            url.setQuery(query)
            reply = self.api.manager.get(QNetworkRequest(url))
            reply.finished.connect(lambda r=reply, key=item["key"], st=s: self._weather_done(r, key, st))

    def _weather_done(self, reply, key, settings):
        raw = bytes(reply.readAll())
        reply.deleteLater()
        try:
            view = weather_view(json.loads(raw), settings)
            view["condition"] = self.tr(view["condition"])
            view["utcOffset"] = json.loads(raw).get("utc_offset_seconds")    # the sun widget's clock
        except (ValueError, TypeError, AttributeError):
            view = {"available": False}
        self._raw["weather:" + key] = view
        self._rebuild()

    # --- calendar ---

    @Slot(int, int, bool, result="QVariantList")
    def calendar(self, year, month, sunday_first):
        return calendar_days(year, month, sunday_first, datetime.now())
