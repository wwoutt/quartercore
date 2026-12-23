# Changelog

What changed in each release of Quartercore. Download a release from the
[releases page](https://github.com/wwoutt/quartercore/releases).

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
