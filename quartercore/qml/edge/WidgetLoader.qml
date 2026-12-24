// Loads the QML component of one XENEON EDGE widget (kiosk and editor preview)
// Author: wwoutt (2026-11-10), written by Claude (Anthropic)
// License: GPL-3.0 or later
// Modified by wwoutt, 2026-11-11: own HTML widgets show in a web view (CustomWidget.qml)
// Modified by wwoutt, 2026-12-23: widget 24, fan curve
// Modified by wwoutt, 2026-12-23: widget 25, AIO
// Modified by wwoutt, 2026-12-23: widget 26, power supply rails
// Modified by wwoutt, 2026-12-23: widget 27, energy costs
// Modified by wwoutt, 2026-12-23: widget 28, RGB effects
// Modified by wwoutt, 2026-12-23: widgets 29-33
// Modified by wwoutt, 2026-12-23: widgets 34-38
// Modified by wwoutt, 2026-12-23: widgets 39-43
// Modified by wwoutt, 2026-12-23: widgets 44-48
// Modified by wwoutt, 2026-12-23: widgets 49-53
// Modified by wwoutt, 2026-12-23: widgets 54-58
// Modified by wwoutt, 2026-12-23: widgets 59-63
// Modified by wwoutt, 2026-12-23: widgets 64-68
// Modified by wwoutt, 2026-12-23: widgets 69-73
// Modified by wwoutt, 2026-12-23: widgets 74-78
// Modified by wwoutt, 2026-12-24: widgets 79-83
// Modified by wwoutt, 2026-12-24: widgets 84-88
// Modified by wwoutt, 2026-12-24: widgets 89-93
// Modified by wwoutt, 2026-12-24: widgets 94-98
// Modified by wwoutt, 2026-12-24: widgets 99-103
// Modified by wwoutt, 2026-12-24: widgets 104-108
// Modified by wwoutt, 2026-12-24: widgets 109-113
// Modified by wwoutt, 2026-12-24: widgets 114-115
//
// Components instead of file URLs: loading a file of this folder by URL from
// here can deadlock Qt's type loader.

import QtQuick

Loader {
    id: loader
    property var widget: ({})
    readonly property var info: edge.data[widget.key] || ({})

    Component { id: clock; ClockWidget { widget: loader.widget; info: loader.info } }
    Component { id: weather; WeatherWidget { widget: loader.widget; info: loader.info } }
    Component { id: mediaPlayer; MediaWidget { widget: loader.widget; info: loader.info } }
    Component { id: battery; BatteryWidget { widget: loader.widget; info: loader.info } }
    Component { id: calendar; CalendarWidget { widget: loader.widget; info: loader.info } }
    Component { id: ring; RingWidget { widget: loader.widget; info: loader.info } }
    Component { id: history; HistoryWidget { widget: loader.widget; info: loader.info } }
    Component { id: cooling; CoolingWidget { widget: loader.widget; info: loader.info } }
    Component { id: profiles; ProfilesWidget { widget: loader.widget; info: loader.info } }
    Component { id: memory; MemoryWidget { widget: loader.widget; info: loader.info } }
    Component { id: storage; StorageWidget { widget: loader.widget; info: loader.info } }
    Component { id: custom; CustomWidget { widget: loader.widget; info: loader.info } }
    Component { id: network; NetworkWidget { widget: loader.widget; info: loader.info } }
    Component { id: power; PowerWidget { widget: loader.widget; info: loader.info } }
    Component { id: gpuDetails; GpuDetailsWidget { widget: loader.widget; info: loader.info } }
    Component { id: homeAssistant; HomeAssistantWidget { widget: loader.widget; info: loader.info } }
    Component { id: processes; ProcessesWidget { widget: loader.widget; info: loader.info } }
    Component { id: system; SystemWidget { widget: loader.widget; info: loader.info } }
    Component { id: fanCurve; FanCurveWidget { widget: loader.widget; info: loader.info } }
    Component { id: aio; AioWidget { widget: loader.widget; info: loader.info } }
    Component { id: psuRails; PsuRailsWidget { widget: loader.widget; info: loader.info } }
    Component { id: energy; EnergyWidget { widget: loader.widget; info: loader.info } }
    Component { id: rgbEffects; RgbEffectsWidget { widget: loader.widget; info: loader.info } }
    Component { id: rgbBrightness; BrightnessWidget { widget: loader.widget; info: loader.info } }
    Component { id: headsetWidget; HeadsetWidget { widget: loader.widget; info: loader.info } }
    Component { id: microphone; MicrophoneWidget { widget: loader.widget; info: loader.info } }
    Component { id: batteryAlert; BatteryAlertWidget { widget: loader.widget; info: loader.info } }
    Component { id: quietMode; QuietModeWidget { widget: loader.widget; info: loader.info } }
    Component { id: fanGrid; FanGridWidget { widget: loader.widget; info: loader.info } }
    Component { id: sensorRow; SensorsWidget { widget: loader.widget; info: loader.info } }
    Component { id: firmware; FirmwareWidget { widget: loader.widget; info: loader.info } }
    Component { id: cpuCores; CoreBarsWidget { widget: loader.widget; info: loader.info; clocks: false } }
    Component { id: cpuClocks; CoreBarsWidget { widget: loader.widget; info: loader.info; clocks: true } }
    Component { id: cpuPower; CpuPowerWidget { widget: loader.widget; info: loader.info } }
    Component { id: diskHealth; DiskHealthWidget { widget: loader.widget; info: loader.info } }
    Component { id: diskActivity; DiskActivityWidget { widget: loader.widget; info: loader.info } }
    Component { id: swapWidget; SwapWidget { widget: loader.widget; info: loader.info } }
    Component { id: services; ServicesWidget { widget: loader.widget; info: loader.info } }
    Component { id: updates; UpdatesWidget { widget: loader.widget; info: loader.info } }
    Component { id: containers; ContainersWidget { widget: loader.widget; info: loader.info } }
    Component { id: boardTemps; BoardTempsWidget { widget: loader.widget; info: loader.info } }
    Component { id: voltagesWidget; VoltagesWidget { widget: loader.widget; info: loader.info } }
    Component { id: journal; JournalWidget { widget: loader.widget; info: loader.info } }
    Component { id: logins; LoginsWidget { widget: loader.widget; info: loader.info } }
    Component { id: kernel; KernelWidget { widget: loader.widget; info: loader.info } }
    Component { id: fps; GameGraphWidget { widget: loader.widget; info: loader.info; frametimes: false } }
    Component { id: frametime; GameGraphWidget { widget: loader.widget; info: loader.info; frametimes: true } }
    Component { id: steam; SteamWidget { widget: loader.widget; info: loader.info } }
    Component { id: steamLauncher; SteamLauncherWidget { widget: loader.widget; info: loader.info } }
    Component { id: steamFriends; SteamFriendsWidget { widget: loader.widget; info: loader.info } }
    Component { id: powerProfile; PowerProfileWidget { widget: loader.widget; info: loader.info } }
    Component { id: gameMode; GameModeWidget { widget: loader.widget; info: loader.info } }
    Component { id: recorder; RecorderWidget { widget: loader.widget; info: loader.info } }
    Component { id: ping; PingWidget { widget: loader.widget; info: loader.info } }
    Component { id: discord; DiscordWidget { widget: loader.widget; info: loader.info } }
    Component { id: twitch; TwitchWidget { widget: loader.widget; info: loader.info } }
    Component { id: achievements; AchievementsWidget { widget: loader.widget; info: loader.info } }
    Component { id: release; ReleaseWidget { widget: loader.widget; info: loader.info } }
    Component { id: wishlist; WishlistWidget { widget: loader.widget; info: loader.info } }
    Component { id: controllers; ControllersWidget { widget: loader.widget; info: loader.info } }
    Component { id: tasks; TasksWidget { widget: loader.widget; info: loader.info } }
    Component { id: pomodoro; PomodoroWidget { widget: loader.widget; info: loader.info } }
    Component { id: timers; TimersWidget { widget: loader.widget; info: loader.info } }
    Component { id: notes; NotesWidget { widget: loader.widget; info: loader.info } }
    Component { id: clipboard; ClipboardWidget { widget: loader.widget; info: loader.info } }
    Component { id: appointment; AppointmentWidget { widget: loader.widget; info: loader.info } }
    Component { id: mail; MailWidget { widget: loader.widget; info: loader.info } }
    Component { id: worldClocks; WorldClocksWidget { widget: loader.widget; info: loader.info } }
    Component { id: dateWeek; DateWeekWidget { widget: loader.widget; info: loader.info } }
    Component { id: countdown; CountdownWidget { widget: loader.widget; info: loader.info } }
    Component { id: timeline; TimelineWidget { widget: loader.widget; info: loader.info } }
    Component { id: shortcuts; ShortcutsWidget { widget: loader.widget; info: loader.info } }
    Component { id: launcher; LauncherWidget { widget: loader.widget; info: loader.info } }
    Component { id: windows; WindowsWidget { widget: loader.widget; info: loader.info } }
    Component { id: desktops; DesktopsWidget { widget: loader.widget; info: loader.info } }
    Component { id: volumes; VolumesWidget { widget: loader.widget; info: loader.info } }
    Component { id: appVolumes; AppVolumesWidget { widget: loader.widget; info: loader.info } }
    Component { id: audioOutput; AudioOutputWidget { widget: loader.widget; info: loader.info } }
    Component { id: spectrum; SpectrumWidget { widget: loader.widget; info: loader.info } }
    Component { id: lyrics; LyricsWidget { widget: loader.widget; info: loader.info } }
    Component { id: spotify; SpotifyWidget { widget: loader.widget; info: loader.info } }
    Component { id: radio; RadioWidget { widget: loader.widget; info: loader.info } }
    Component { id: podcasts; PodcastsWidget { widget: loader.widget; info: loader.info } }
    Component { id: micLevel; MicLevelWidget { widget: loader.widget; info: loader.info } }
    Component { id: speedTest; SpeedTestWidget { widget: loader.widget; info: loader.info } }
    Component { id: networkDevices; NetworkDevicesWidget { widget: loader.widget; info: loader.info } }
    Component { id: connection; ConnectionWidget { widget: loader.widget; info: loader.info } }
    Component { id: vpn; VpnWidget { widget: loader.widget; info: loader.info } }
    Component { id: externalIp; ExternalIpWidget { widget: loader.widget; info: loader.info } }
    Component { id: pingMonitor; PingMonitorWidget { widget: loader.widget; info: loader.info } }
    Component { id: truenas; TrueNasWidget { widget: loader.widget; info: loader.info } }
    Component { id: cameras; CamerasWidget { widget: loader.widget; info: loader.info } }
    Component { id: doorbell; DoorbellWidget { widget: loader.widget; info: loader.info } }
    Component { id: haEnergy; HaEnergyWidget { widget: loader.widget; info: loader.info } }
    Component { id: thermostat; ThermostatWidget { widget: loader.widget; info: loader.info } }
    Component { id: haRooms; HaRoomsWidget { widget: loader.widget; info: loader.info } }
    Component { id: haScenes; HaScenesWidget { widget: loader.widget; info: loader.info } }
    Component { id: presence; PresenceWidget { widget: loader.widget; info: loader.info } }
    Component { id: appliances; AppliancesWidget { widget: loader.widget; info: loader.info } }
    Component { id: parcels; ParcelsWidget { widget: loader.widget; info: loader.info } }
    Component { id: news; NewsWidget { widget: loader.widget; info: loader.info } }
    Component { id: prices; PricesWidget { widget: loader.widget; info: loader.info } }
    Component { id: rain; RainWidget { widget: loader.widget; info: loader.info } }
    Component { id: air; AirWidget { widget: loader.widget; info: loader.info } }
    Component { id: sunMoon; SunMoonWidget { widget: loader.widget; info: loader.info } }
    Component { id: travel; TravelWidget { widget: loader.widget; info: loader.info } }
    Component { id: departures; DeparturesWidget { widget: loader.widget; info: loader.info } }
    Component { id: photos; PhotosWidget { widget: loader.widget; info: loader.info } }
    Component { id: daily; DailyWidget { widget: loader.widget; info: loader.info } }
    Component { id: webPage; WebPageWidget { widget: loader.widget; info: loader.info } }

    sourceComponent: ({
        "xeneon-clock": clock, "xeneon-weather": weather, "xeneon-media-player": mediaPlayer,
        "xeneon-battery-status": battery, "xeneon-calendar": calendar,
        "xeneon-cpu-temp": ring, "xeneon-cpu-load": ring, "xeneon-gpu-temp": ring, "xeneon-gpu-load": ring,
        "xeneon-device-temp": ring, "xeneon-device-rpm": ring, "xeneon-temperature-history": history,
        "xeneon-cooling-overview": cooling, "xeneon-profile-shortcuts": profiles, "xeneon-memory": memory,
        "xeneon-storage": storage, "custom": custom,
        "xeneon-network": network, "xeneon-power": power, "xeneon-gpu-details": gpuDetails,
        "xeneon-homeassistant": homeAssistant, "xeneon-ha-buttons": homeAssistant,
        "xeneon-processes": processes, "xeneon-system": system,
        "xeneon-fan-curve": fanCurve, "xeneon-aio": aio, "xeneon-psu-rails": psuRails, "xeneon-energy": energy,
        "xeneon-rgb-effects": rgbEffects,
        "xeneon-rgb-brightness": rgbBrightness, "xeneon-headset": headsetWidget,
        "xeneon-microphone": microphone, "xeneon-battery-alert": batteryAlert, "xeneon-quiet-mode": quietMode,
        "xeneon-fan-grid": fanGrid, "xeneon-sensors": sensorRow, "xeneon-firmware": firmware,
        "xeneon-cpu-cores": cpuCores, "xeneon-cpu-clocks": cpuClocks,
        "xeneon-cpu-power": cpuPower, "xeneon-disk-health": diskHealth, "xeneon-disk-activity": diskActivity,
        "xeneon-swap": swapWidget, "xeneon-services": services,
        "xeneon-updates": updates, "xeneon-containers": containers, "xeneon-board-temps": boardTemps,
        "xeneon-voltages": voltagesWidget, "xeneon-journal": journal,
        "xeneon-logins": logins, "xeneon-kernel": kernel, "xeneon-fps": fps, "xeneon-frametime": frametime,
        "xeneon-steam": steam,
        "xeneon-steam-launcher": steamLauncher, "xeneon-steam-friends": steamFriends,
        "xeneon-power-profile": powerProfile, "xeneon-game-mode": gameMode, "xeneon-recorder": recorder,
        "xeneon-ping": ping, "xeneon-discord": discord, "xeneon-twitch": twitch,
        "xeneon-achievements": achievements, "xeneon-release": release,
        "xeneon-wishlist": wishlist, "xeneon-controllers": controllers, "xeneon-tasks": tasks,
        "xeneon-pomodoro": pomodoro, "xeneon-timers": timers,
        "xeneon-notes": notes, "xeneon-clipboard": clipboard, "xeneon-appointment": appointment,
        "xeneon-mail": mail, "xeneon-world-clocks": worldClocks,
        "xeneon-date-week": dateWeek, "xeneon-countdown": countdown, "xeneon-timeline": timeline,
        "xeneon-shortcuts": shortcuts, "xeneon-launcher": launcher,
        "xeneon-windows": windows, "xeneon-desktops": desktops, "xeneon-volumes": volumes,
        "xeneon-app-volumes": appVolumes, "xeneon-audio-output": audioOutput,
        "xeneon-spectrum": spectrum, "xeneon-lyrics": lyrics, "xeneon-spotify": spotify, "xeneon-radio": radio,
        "xeneon-podcasts": podcasts, "xeneon-mic-level": micLevel, "xeneon-speedtest": speedTest,
        "xeneon-network-devices": networkDevices, "xeneon-connection": connection, "xeneon-vpn": vpn,
        "xeneon-external-ip": externalIp, "xeneon-ping-monitor": pingMonitor, "xeneon-truenas": truenas,
        "xeneon-cameras": cameras, "xeneon-doorbell": doorbell, "xeneon-ha-energy": haEnergy,
        "xeneon-thermostat": thermostat, "xeneon-ha-rooms": haRooms, "xeneon-ha-scenes": haScenes,
        "xeneon-presence": presence, "xeneon-appliances": appliances, "xeneon-parcels": parcels,
        "xeneon-news": news, "xeneon-prices": prices, "xeneon-rain": rain, "xeneon-air": air,
        "xeneon-sun-moon": sunMoon, "xeneon-travel": travel, "xeneon-departures": departures, "xeneon-photos": photos,
        "xeneon-daily": daily, "xeneon-web-page": webPage
    })[widget.template] || null
}
