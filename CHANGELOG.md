# Changelog

What changed in each release of Quartercore. Download a release from the
[releases page](https://github.com/wwoutt/quartercore/releases).

## 0.42.0 (2026-12-27)

- **All widgets in one window**: "Add widget" and "Widget store" became one. It shows every
  widget with what it does, in groups (computer, gaming, smart home, ...), with a search field.
  Widgets of the store are between the others, marked "not installed". Widgets of the
  community stay in a group of their own, because nobody reviewed them.

- **Fixed**: the AIO widget showed a fan and 0.0 °C instead of the cooler, on an iCUE LINK hub
  with fans that have no temperature sensor. The temperature widgets no longer show 0.0 °C for
  such fans.

## 0.41.1 (2026-12-27)

- **Fixed**: the buttons of the audio output, radio, scenes, rooms, shortcuts, Spotify, Steam
  games and board temperature widgets now fill the whole widget, whatever its size, and their
  text grows along. Before, a high widget stayed partly empty.

## 0.41.0 (2026-12-27)

Every device OpenLinkHub knows now has a page in Quartercore:

- **Controllers have their own page**: the SCUF ENVISION PRO and ENVISION PRO V2, on the
  cable or wireless. Effect, brightness and colour, vibration left and right, the
  thumbsticks as a mouse, a curve with four presets and dead zones for both sticks and
  triggers, sleep timer, device profiles and all buttons. OpenLinkHub still drives the
  controller. Not tested on a real one: reports are welcome.
- **Commander hubs and coolers have their own page**: Commander Core, Core XT, DUO and PRO,
  the all-in-one coolers that connect by USB, and the CORSAIR ONE. Speed and temperature of
  every fan, pump and probe, a temperature profile or pump speed for each, effects and own
  colours, labels, the LED ports, the screen on the pump, RGB cluster, OpenRGB and device
  profiles. OpenLinkHub still drives the cooler and protects it against overheating. Not
  tested on real ones: reports are welcome. Colours per LED and pictures for the screen
  are still set in the browser.
- **Lighting, screens and the NEXUS have their own page**: Lighting Node CORE and PRO, LT100,
  the ST100 headset stand, the MM700 and MM800 mouse mats, the XC7 and NAUTILUS LCD screens
  and the iCUE NEXUS. Effects, brightness, zone colours on a drawing of the device, the LED
  ports, the light a device shows when OpenLinkHub has stopped, the equalizer of the ST100,
  what a screen shows, and device profiles. Not tested on real ones: reports are welcome.
  Pictures for a screen are still chosen in the browser, and so is a cooler's temperature
  on the NEXUS.
- **Memory has its own page**: temperature, effect and own colours per module, brightness, RGB
  cluster, OpenRGB and device profiles. Not tested on real modules: reports are welcome.
- **Motherboard fan headers have their own page**, for the boards OpenLinkHub knows: speed,
  temperature profile and who drives each fan, the motherboard or OpenLinkHub. Not tested on a
  real one: reports are welcome.
- Power supplies with the older USB dongle use the power supply page.
- The tray menu sets the speed of the Commander hubs and coolers too.
- **Fixed**: quiet mode, game mode and the tray menu could send a temperature profile to a pump
  that only knows fixed speeds. OpenLinkHub then put the pump on its slowest speed without
  saying so. Such a pump is now left alone, and so are fans the motherboard drives itself.
- **Fixed**: the quiet mode widget stayed "off" when one fan or pump couldn't have the quiet
  profile, so it couldn't be turned back to normal.
- **Fixed**: an equalizer slider could let go halfway, when the page was refreshed during the drag.
- **Fixed**: dragging a point of a temperature profile up or down could scroll the page
  instead, which left the point halfway.

## 0.40.0 (2026-12-27)

The kiosk, for every computer:

- **Any screen**: the kiosk can go to any connected screen or be a normal window
  (Settings, Kiosk), with a zoom. "Fit to this screen" gives the grid the number of
  cells that suits the screen; widgets that don't fit go to a new page.
- **Pages**: swipe between them or tap the name at the bottom. A page can show by
  itself while a Steam game runs or between two times of the day.
- **The same widget more than once**, for example the weather in two cities. Some
  kinds share one source (the editor says so).
- **Night mode**: darker or black between two times; a touch makes it bright for a
  minute.
- **Undo and redo**, step by step (Ctrl+Z), and a search field for adding widgets.
- **Backups**: the last 10 saved layouts can be put back. Export a layout for
  yourself, or to share: then without texts, addresses, places, devices and passwords.
- The layout file and its backups are now only readable by you, because widget
  settings can hold passwords.

The rest:

- **Without OpenLinkHub** the overview and the tray show the temperatures, load and
  memory Quartercore reads itself.
- **Warnings on the desktop** (off until you turn them on) for a hot CPU or GPU, a
  full disk and an almost empty battery.
- **German and French.** Written by an AI, not checked by native speakers;
  corrections are welcome.
- **Fixed**: with English as language the window froze when a page was opened from
  the tray menu.
- **Fixed**: the window did not open on a desktop without KDE's Qt style, or without
  QtWebEngine. It now uses Qt's Fusion style, and only the own HTML widgets and web
  pages need QtWebEngine.
- The tests run on GitHub for every change.

## 0.39.0 (2026-12-27, released together with 0.40.0)

More settings for the kiosk widgets:

- **Every widget**: hide the title or put it in the middle or on the right, pick the
  background colour, make the background see-through, and turn the border off.
- **Audio output, device volume**: tick the outputs and microphones to show and give
  them an own name (none ticked shows all, like before).
- **Program volume**: hide programs, such as the system sounds.
- **Microphone, microphone level**: pick the microphone instead of the default one.
- **CPU and GPU temperature and load, device temperature and RPM**: own yellow and red
  levels.
- **Storage**: several file systems at once with own names, red from a fill level.
- **GPU details, system info**: tick the lines to show.
- **Date and time, world clocks**: 12 or 24 hours, seconds, and the date format.
- **Calendar**: week numbers.
- **Media player**: pick the player to show (Spotify, Firefox, …), even when it is paused.
- **Battery status**: several devices at once with own names, red from an own level.
- **Disk activity**: tick the disks to show, with own names.
- **Containers**: only the running ones.
- **Network devices**: hide devices by IP or MAC address.
- **News**: up to five feeds mixed, newest first, with the name of each feed.
- **Departures**: only some lines, and only towards a direction.
- **Memory**: red from a fill level.
- **Top processes, window switcher**: hide programs; **system log errors**: leave
  programs out.
- **Tasks**: hide finished tasks. **Parcels**: hide delivered ones.
- **Photos**: fill the widget (the photo is cropped) instead of fitting it.
- **Steam friends**: all, online, or only friends in a game.
- **Wishlist deals**: a highest price.
- **Shortcut buttons, app launcher, audio output**: a fixed number of columns; the
  launcher can hide the names.
- **Virtual desktops**: own names. **Who is home**: hide the pictures.
- **Sun and moon**: only the sun or only the moon.

**Updates with one button.** Quartercore looks on GitHub for a newer version of itself
and of the widgets from the store, shortly after the start and every six hours (a switch
in the settings turns it off). When there is one:

- a button in the main window and the layout editor updates everything at once: first the
  store widgets, then Quartercore with all built-in widgets, which then starts again. When
  installing fails, the old version is put back;
- on the kiosk, a store widget with an update gets its own badge, and there is a button for
  a new Quartercore;
- nothing is installed before you press a button. A community widget that runs code opens
  in the store first, so you can read the new code.

**All headsets have their own page.** HS55 WIRELESS, HS80 RGB (wired and wireless), HS80 MAX V2,
VIRTUOSO, VIRTUOSO SE, VIRTUOSO XT, VIRTUOSO MAX, VOID ELITE and VOID V2 no longer open the web
interface. Each page shows only what that headset has; the VIRTUOSO MAX gets noise cancelling and
its two wheels. quartercore-core can also drive the HS80 MAX V2 itself (same protocol as the HS80
MAX). Only the HS80 MAX WIRELESS is tested on a real headset: reports about the others are welcome.

**All mice have their own page.** DARK CORE, DARKSTAR, GLAIVE, HARPOON, IRONCLAW, KATAR, M55, M65,
M75, NIGHTSABRE, NIGHTSWORD, SABRE and SCIMITAR, on the cable or wireless: DPI stages with their
colours, effect, brightness and zone colours, polling rate, sleep timer, lift height, angle snapping
and the other sensor settings, tilt gestures, device profiles and all buttons, each where the mouse
has it. OpenLinkHub still drives the mouse. Not tested on real mice: reports are welcome.

The settings form has a new pick list for this: tick entries, and name them.

## 0.38.0 (2026-12-24)

The last two widgets of the list of 100 ideas:

- **Of the day**: a quote or a word with its meaning, the same all day and a new one
  tomorrow. Quotes of old writers and proverbs, words in English or Dutch (by the
  language of the app), or your own file with one per line. Nothing is fetched.
- **Web page**: any page in the kiosk, such as a Home Assistant or Grafana dashboard.
  Logins stay in a profile of its own; links to other sites can be blocked, the page
  can be zoomed, reloaded on a timer, and made look-only.

## 0.37.0 (2026-12-24)

Five new kiosk widgets:

- **Air and pollen**: the European air quality index with fine dust, ozone and NO₂,
  and the pollen of now (Open-Meteo; pollen only in Europe).
- **Sun and moon**: sunrise, sunset and day length with the sun's arc, and the moon
  phase with the next full or new moon. Calculated on this computer, no internet.
- **Travel time**: minutes by car for your own routes (public OSRM router, without
  traffic) or from travel-time sensors of Home Assistant (Waze, Google Maps …, with
  traffic); turns red when it takes much longer than usual.
- **Departures**: the next buses, trams and trains at a stop, with delays, tracks and
  cancellations, from the open timetables of Transitous (De Lijn, NMBS/SNCB, NS and
  many more, worldwide). No account or key needed.
- **Photos**: a slideshow of a folder on this computer (your Pictures folder by
  default), fading from one photo to the next.

## 0.36.0 (2026-12-24)

Five new kiosk widgets:

- **Appliances**: how long the washing machine, dishwasher or dryer still runs and
  when it is ready, from Home Assistant (remaining-time, end-time or status
  sensors), with a message when one is done.
- **Parcels**: what is on its way, from the parcel sensors of Home Assistant
  (PostNL, DHL, 17TRACK, Parcel …).
- **News**: the newest headlines of any RSS or Atom feed; a tap opens the article
  in the browser of the desktop.
- **Prices**: crypto (CoinGecko) and stocks (Yahoo Finance) with today's change,
  only to look at. No account or key needed.
- **Rain**: the next two hours of rain from Open-Meteo, anywhere in the world, and
  the Buienradar map in the Netherlands and Belgium. Takes the place of the weather
  widget.

## 0.35.0 (2026-12-24)

Five new kiosk widgets for Home Assistant:

- **Energy**: solar, the grid (to or from it) and the battery now, the home's use,
  and today's solar energy, import, export and how much you used yourself. You
  choose the power sensors (W or kW).
- **Thermostat**: the temperature now, the target with big minus and plus buttons
  and the modes (off, heat, auto …). Several taps in a row are one change.
- **Lights per room**: one button per Home Assistant area with lights, lit with how
  many are on; a tap turns the room on or off.
- **Scenes**: your scenes (and scripts) as buttons; the one that ran last lights up.
  Empty: every scene.
- **Who is home**: the people of Home Assistant with their picture, the ones at home
  lit, the others with their zone.

Fixed: the doorbell widget of 0.34.0 always said to choose entities, because the
general Home Assistant widget took it over.

## 0.34.0 (2026-12-24)

Five new kiosk widgets for the internet and the home lab:

- **External IP**: the address the internet sees, your provider and place, from
  ipinfo.io (free, no account), with the time it last changed. It can stay hidden
  until you tap it, handy when you stream.
- **Ping monitor**: your own list of addresses (`NAS=192.168.1.10 | Site=example.org:443`)
  with their latency, the last 30 results and the uptime; ICMP through `ping`, or TCP
  when you give a port.
- **TrueNAS**: every pool with its health and how full it is, and the open alerts.
  It uses the JSON-RPC API of TrueNAS 25.04 and later over `wss://` with an API key
  (best of a user with read-only rights). Plain http is refused, because TrueNAS
  revokes a key that is sent without it. A self-signed certificate is accepted only
  when you turn that on.
- **Cameras**: the latest image of every Frigate camera (its address, like
  `http://nas:5000`) or of Home Assistant cameras, refreshed every few seconds; a
  tap shows one big. The images go through Quartercore, so the Home Assistant token
  never leaves it.
- **Doorbell**: when your Home Assistant doorbell (a `binary_sensor` or an `event`)
  rings, the camera fills the widget for a while and a notification pops up;
  otherwise it shows the last ring.

## 0.33.0 (2026-12-24)

Five new kiosk widgets for the microphone and the network:

- **Microphone level**: a live meter of the default microphone with its peak, a
  mute button and "too loud" when it clips. Read with `parec` or `pw-record`; the
  sound stays on this computer.
- **Speed test**: latency, download and upload on a tap, through Cloudflare's speed
  test (speed.cloudflare.com). Nothing is sent until you tap; the last result
  stays.
- **Network devices**: the devices your computer has seen in the network lately
  (the kernel's neighbour table, `ip neigh`; no scan is sent), the ones online lit,
  with names from reverse DNS or your own (`NAS=192.168.1.10`).
- **Connection**: the wifi network, signal bars, band and speed (NetworkManager, or
  `/proc/net/wireless`), or the wired link and its speed, with the IP address.
- **VPN**: whether a VPN is on, Tailscale's state with its devices online and exit
  node, and NetworkManager VPNs (WireGuard too) that switch on and off with a tap.

## 0.32.0 (2026-12-24)

Five new kiosk widgets for music and listening:

- **Music spectrum**: bars that move with whatever the computer plays, 20 times a
  second. It listens to the monitor of the default output with `parec` or
  `pw-record`; the sound stays on this computer.
- **Lyrics**: the lyrics of the song that plays now, the current line lit and kept
  in the middle. They come from [LRCLIB](https://lrclib.net) (free, no account),
  which gets the artist, title, album and length of the song.
- **Spotify playlists**: your playlists, albums or artists as buttons
  (`Name=Spotify link`); a tap plays it in the Spotify app, or opens it when
  Spotify isn't running.
- **Internet radio**: favourite stations as buttons (`Name=https://stream link`),
  played by Quartercore itself, with a volume slider.
- **Podcasts**: the newest episodes of your podcast feeds (RSS links) with how far
  you got; a tap plays or pauses and picks up where you left off, with 15 s back
  and 30 s ahead. The progress is kept in `podcast-progress.json` in the
  Quartercore settings folder.

## 0.31.0 (2026-12-24)

Five new kiosk widgets for windows and sound:

- **Window switcher**: your open windows as buttons with their icons; a tap brings
  one forward, a tap on the active one minimizes it. Works on KDE Plasma (Wayland
  and X11) through a small KWin script, and with wmctrl on other X11 desktops.
- **Virtual desktops**: one button per desktop, the current one lit; a tap
  switches. KDE Plasma, or wmctrl on X11.
- **Volume per device**: a slider and a mute button for every audio output, and
  with "Microphones too" for every microphone.
- **Volume per program**: the same for every program that plays sound.
- **Audio output**: one button per output (speakers, headset, HDMI); a tap makes
  it the default.

The audio widgets use `pactl`, which PipeWire (pipewire-pulse) and PulseAudio both
have; each widget says so when it can't find what it needs.

## 0.30.0 (2026-12-24)

Five new kiosk widgets for the day and for starting things:

- **Date and week**: the day, the ISO week number and how far the year is.
- **Countdown**: days (and on the last day hours) until a date of your own, such
  as a holiday; with "every year" it counts to the next birthday and shows the age.
- **Today's timeline**: today's appointments as blocks on the hours, side by side
  when they overlap, with a line at the time now. Same sources as the next
  appointment widget: an iCalendar link or a Home Assistant calendar.
- **Shortcut buttons**: one tap for a key combination (`keys:ctrl+shift+t`), a KDE
  shortcut (`kde:kwin/Overview`), a command (`run:konsole`) or a link
  (`open:https://…`). Key combinations need ydotool with its daemon (`ydotoold`)
  on Wayland, or xdotool on X11; the button says so when neither is there.
  Commands start without a shell.
- **App launcher**: your apps with their own icons from the icon theme
  (`org.kde.konsole, firefox, steam`); a tap starts one.

## 0.29.0 (2026-12-23)

Five new kiosk widgets for the desk:

- **Notepad**: a quick scratch pad on the screen, saved by itself a second after
  typing (in `~/.config/Quartercore/notes.json`, one text per notepad).
- **Clipboard history**: what you copied last; a tap puts an entry back on the
  clipboard. Uses KDE's clipboard history (Klipper) when it's there. Mind that the
  entries are visible on the screen, so also copied passwords unless your password
  manager hides them from the history.
- **Next appointment**: what comes next with a countdown, and the ones after it. From
  an iCalendar link (`https://` or `webcal://`, such as the secret address of a
  Google or Nextcloud calendar) or a Home Assistant calendar. Repeating
  appointments, exceptions, moved occurrences and time zones are handled.
- **Unread mail**: the number of unread messages and the newest senders and
  subjects, over IMAP with TLS (port 993) or STARTTLS (143). The folder is opened
  read-only, so nothing is marked read. Many providers need an app password.
- **World clocks**: the time in other time zones (`Tokyo=Asia/Tokyo`), with the day
  and the difference from here.

The calendar link and the mail password are stored in the widget settings
(`~/.config/Quartercore/xeneon-edge.json`), like the Home Assistant token.

## 0.28.0 (2026-12-23)

Five new kiosk widgets, for games and for getting things done:

- **Wishlist deals**: games on your Steam wishlist that are on sale now, with the
  discount, the price and until when. No key needed; your wishlist must be public.
  Only Steam: GOG has no public wishlist API.
- **Controllers**: connected game pads, over USB or Bluetooth, with their battery
  when the kernel reports one.
- **Tasks**: your own task list (in `~/.config/Quartercore/tasks.json`) or a Home
  Assistant to-do list. Tap to tick off, hold to remove, type to add.
- **Pomodoro**: work and break periods with a ring, rounds and a long break; a
  desktop notification when a period ends.
- **Stopwatch and timers**: a stopwatch with laps, and timers started with one tap
  (your own minutes); a finished timer blinks and notifies until you tap it away.

## 0.27.0 (2026-12-23)

Five new kiosk widgets for playing online:

- **Ping**: round trip time to a game server, with average, jitter, loss and a
  graph. Uses the ping program, or the time a TCP connection takes when you set a port.
- **Discord**: the voice channel you're in, who's there, and buttons to mute and
  deafen. Discord only allows this for apps of your own: make an app at
  discord.com/developers, put its client ID and secret in the widget's settings
  and allow it once in the window Discord shows. The token is kept in
  `~/.config/Quartercore/discord-token.json`, readable only by you.
- **Twitch**: which of your channels are live, with game and viewers; a tap opens
  the stream. Needs the client ID and secret of an app you register at dev.twitch.tv.
- **Achievements**: Steam achievements of the game you play or played last, with
  the most recent ones. Needs your Steam Web API key; your game details must be public.
- **Release countdown**: days until a game comes out, from your own date or the
  date on its Steam store page.

## 0.26.0 (2026-12-23)

Five new kiosk widgets for gaming:

- **Steam launcher**: a button per installed Steam game, the ones played last
  first; a tap starts the game.
- **Steam friends**: which friends are online and what they play. Needs your own
  Steam Web API key (steamcommunity.com/dev/apikey) in the widget's settings,
  shown as dots; your SteamID64 is found by itself. Your friends list must be public.
- **Power profile**: power saver, balanced or performance through
  power-profiles-daemon (or tuned-ppd), one tap to switch; no root needed.
- **Game mode**: one tap turns on Do Not Disturb, the performance profile and, if
  you choose one, a fan profile; another tap puts everything back. Do Not Disturb
  ends by itself when Quartercore stops.
- **Recording**: start or stop recording and save the replay in OBS (through
  its WebSocket server, with the password in the widget's settings), or save
  the replay of a running gpu-screen-recorder.

Widget settings can be secret now (shown as dots in the editor).

## 0.25.0 (2026-12-23)

Five new kiosk widgets for the system and for gaming; none of them needs OpenLinkHub:

- **Logins**: logins, sudo use and failed attempts of the last hours, from the
  system log, with the newest lines.
- **Kernel and drivers**: the running kernel and the driver of every graphics
  card (NVIDIA open or closed module, AMD, Intel), with a notice when a newer
  NVIDIA driver is installed and a restart is needed.
- **FPS**: frames per second of the running game, average, 1 % low and a graph.
- **Frame times**: the time per frame, average, worst, the number of spikes and a graph.
  Both read MangoHud's log files: turn on its log with `output_folder`,
  `autostart_log=1` and `log_interval=100` in `~/.config/MangoHud/MangoHud.conf`.
- **Steam**: the game being played with this session's time and the total play
  time, or else the game played last.

Fixed: the CPU power graph (0.23) showed a full area instead of the watts over time.

## 0.24.0 (2026-12-23)

Five more kiosk widgets about the computer; none of them needs OpenLinkHub:

- **Updates**: how many updates wait, for the system (rpm-ostree, dnf, apt,
  pacman's `checkupdates` or zypper, whichever the computer has) and for
  Flatpak. Checks every 6 hours by default; you can choose. On image-based
  Fedora (Bazzite, Silverblue) each check starts rpm-ostree, which may log one
  harmless error about image metadata.
- **Containers**: your podman (or docker) containers, running ones first;
  red when one stopped with an error.
- **Board temperatures**: motherboard, chipset, VRM and memory sensors, as
  lm-sensors sees them; red from a temperature you choose.
- **Voltages**: every voltage the sensors report (Vcore, 12 V and so on).
  Many boards need a sensor driver such as it87 or nct6775 for these.
- **System log errors**: how many errors the system log got in the last hours,
  by program, and the newest ones.

## 0.23.0 (2026-12-23)

Five new kiosk widgets about the computer itself; none of them needs OpenLinkHub:

- **CPU power**: the watts of the processor (RAPL, Intel and AMD), its parts and
  a graph. Linux lets only root read these counters; `tools/allow-cpu-power.sh`
  allows it once, if you accept the small risk the README explains.
- **Disk health**: SMART of every drive through UDisks2, without root: healthy,
  watch (reallocated sectors, media errors, worn out) or failing, with
  temperature, hours and wear.
- **Disk activity**: reading and writing per disk, live.
- **Swap**: how much swap is used, and how well zram compresses.
- **Services**: the systemd services you choose (system or user), green when
  they run, red when they failed or stopped.

## 0.22.0 (2026-12-23)

Five new kiosk widgets for cooling and the processor:

- **Fan grid**: a small tile per fan or pump with its speed, filled by how fast
  it turns; a stopped fan turns red. All devices, or one you choose.
- **Temperature sensors**: every temperature of the devices in a row, red from
  a temperature you choose.
- **Firmware**: the firmware version of every device OpenLinkHub knows.
  (OpenLinkHub doesn't say when a newer firmware exists, so there is no update notice.)
- **CPU cores**: a bar per core with its load, red from 90 %. Read from
  `/proc/stat`, also without OpenLinkHub.
- **CPU clocks**: a bar per core with its clock speed, from cpufreq or
  `/proc/cpuinfo`, also without OpenLinkHub.

## 0.21.0 (2026-12-23)

Five new kiosk widgets for the peripherals:

- **RGB brightness**: one big slider for the brightness of every device that has one.
- **Headset**: battery, sidetone on/off and its level, and a button per headset
  profile. Finds the headset by itself.
- **Microphone**: shows big and red when the default microphone is muted; a tap
  mutes or unmutes it. Works with PipeWire (`wpctl`) or PulseAudio (`pactl`),
  any microphone, also without OpenLinkHub.
- **Battery alert**: calm while all batteries are fine, red with the devices
  below a level you choose (charging devices don't count).
- **Quiet mode**: one tap puts every fan and pump on a quiet profile, another
  tap back to the normal one.

## 0.20.0 (2026-12-23)

The first release. Everything up to here (device pages, temperature profiles,
lighting, the native XENEON EDGE kiosk and layout editor, own HTML widgets and
the widget store, quartercore-core) is in it, plus five new kiosk widgets:

- **Fan curve**: the fan or pump curve of a temperature profile, with a dot at
  the current temperature and the speed the curve gives there.
- **AIO cooler**: liquid temperature (red from a temperature you choose), pump
  speed and a graph of the last minutes. Finds the AIO by itself.
- **Power supply rails**: power, voltage and current per rail; a voltage more
  than 5 % off turns red.
- **Energy costs**: energy and cost of today, this week and this month, added up
  from the power supply while Quartercore runs.
- **RGB effects**: one button per effect; a tap sets it on every device that has it.

Also: the GPU load gauge shows a steadier value (average of 5 seconds, moves by
3 points or more).
