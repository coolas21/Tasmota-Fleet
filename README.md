![Tasmota Fleet logo](images/logo.svg#gh-light-mode-only)![Tasmota Fleet logo](images/logo_white.svg#gh-dark-mode-only)

Give every [Tasmota](https://github.com/arendst/Tasmota) device a **base firmware of its own**: its Wi-Fi, MQTT, topic, template, GPIOs, **rules, timers and settings compiled in**. After a factory reset or 7 quick power cycles, a device comes back **working on its own**. You don't join a setup hotspot or type anything in.
_Built locally on Home Assistant with PlatformIO. No accounts, no cloud._

[![GitHub release](https://img.shields.io/github/v/release/coolas21/Tasmota-Fleet?include_prereleases)](https://github.com/coolas21/Tasmota-Fleet/releases)
[![License](https://img.shields.io/github/license/coolas21/Tasmota-Fleet.svg)](LICENSE)
[![Tasmota](https://img.shields.io/badge/Tasmota-16.1.0-1fa3ec.svg)](https://github.com/arendst/Tasmota/releases)
[![Home Assistant app](https://img.shields.io/badge/Home%20Assistant-app-41bdf5.svg?logo=homeassistant&logoColor=white)](https://www.home-assistant.io/)
![Supports amd64 Architecture](https://img.shields.io/badge/amd64-yes-green.svg)

<hr></hr>

## Why Tasmota Fleet?

A Tasmota device that gets reset (a long button press, a power flicker, a mistaken `Reset 1`) loses everything. It wakes up as a `tasmota-XXXX` hotspot with no Wi-Fi, no MQTT, no template and no rules. With 30 devices around a house, that's a ladder, a phone and half an hour per device. Tasmota Fleet makes **reset mean "back to this device's normal self"**.

| Area | What you get |
|---|---|
| **Per-device base firmware** | One build per device with `STA_SSID`, `MQTT_*`, `MQTT_TOPIC`, names, `USER_TEMPLATE`, `USER_RULE1-3` and `USER_BACKLOG` (GPIOs, PulseTime, SwitchMode, SetOptions, timezone/DST, latitude/longitude, timers, TuyaMCU, DimmerRange, device groups) compiled in |
| **Made from your live devices** | `toolbox/make_device.py <ip>` reads a working device and writes its settings file. Passwords are decoded locally from the device's own config backup and never printed |
| **Local build** | A Home Assistant **app** with PlatformIO, the same toolchain TasmoCompiler uses. It downloads only the public Tasmota source |
| **Over-the-air install** | `toolbox/deploy.py`: ESP8266 goes through `tasmota-minimal` automatically, ESP32 goes through safeboot. The firmware file is served from HA only for the download and then deleted |
| **Fleet rollout** | `toolbox/rollout.sh` installs in batches, checks each device comes back, then the next batch starts |
| **Reset that heals** | `SetOption65 0`: **7 quick power cycles = back to this device's base firmware**. Or keep it disabled, your choice |
| **Upgrades** | New Tasmota version: change one line, rebuild every device, roll out |
| **Example fleet document** | [docs/fleet-example.html](docs/fleet-example.html): a real 30-device home fleet (switches, Tuya dimmers, garage doors, a coop door) with every rule and note, personal details removed |

<hr></hr>

## What's in here

| | |
|---|---|
| 📚 **[Device library](devices/)** | Build **one** device: parts, wiring, template, rules, settings and Home Assistant config for each |
| &nbsp;&nbsp;↳ [Garage door opener](devices/garage-door-opener/) | Open / close / stop with real Opening, Closing and **Stopped** states, power-flicker safe, optional **cat door** |
| &nbsp;&nbsp;↳ [Light switch](devices/light-switch/) | Treatlife SS01S: double-press controls another light, self-restart, ESP32-C3 chip swap + capacitor fix |
| &nbsp;&nbsp;↳ [WLED dimmer remote](devices/wled-dimmer-remote/) | A Tuya wall dimmer that runs **WLED under-cabinet lights** by slider position |
| &nbsp;&nbsp;↳ [BLE scene remote](devices/ble-scene-remote/) | eWeLink **Bluetooth remotes** trigger room scenes, no hub, with a "deaf Bluetooth" watchdog |
| 🧰 **[Toolbox](toolbox/)** | Run a whole fleet: make each device's settings file, back up, install over Wi-Fi, roll out in batches |
| 🏗️ **[Tasmota Builder](tasmota_builder/)** | The Home Assistant app that compiles each device's **base firmware**, and flashes new chips over USB |
| 📄 **[Example fleet](docs/fleet-example.html)** | A real 30-device home fleet document with every rule and note |

<hr></hr>

## Easy install

[![Open your Home Assistant instance and show the add app repository dialog with this repository URL pre-filled.](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fcoolas21%2FTasmota-Fleet)

Or in Home Assistant: **Settings → Apps → App store → ⋮ → Repositories** and add `https://github.com/coolas21/Tasmota-Fleet`. Then install **Tasmota Builder**. Full instructions are in the app's [Documentation tab](tasmota_builder/DOCS.md).

If you like **Tasmota Fleet**, give it a star ⭐

## Disclaimer

:warning: **DANGER OF ELECTROCUTION** :warning:

Most of these devices sit on mains electricity (AC power). Opening, rewiring or re-flashing them is dangerous if you don't know exactly what you are doing. Never connect a serial programmer to a device that is connected to mains. If in doubt, call an electrician. Remember: _**SAFETY FIRST**_.

The firmware files and device settings files this produces contain your **Wi-Fi and MQTT passwords**. Keep `/share/tasmota_build/devices` and `/share/tasmota_build/out` private and **never commit them**.

No responsibility or liability is taken for using this software. Always keep a backup (`toolbox/backup.sh`) and test on one device first.

## Quick start

```bash
# 1. back up the devices you'll touch
bash toolbox/backup.sh 192.168.1.25 192.168.1.26

# 2. one settings file per device, made from the live device
python3 -I toolbox/make_device.py 192.168.1.25 192.168.1.26

# 3. build (from Home Assistant, or the app's Start button)
ha apps start local_tasmota_builder          # or <repo-id>_tasmota_builder when added as a repository

# 4. test one device: install, then factory-reset it and watch it come back
python3 -I toolbox/deploy.py 192.168.1.25 frontdoor

# 5. roll out in batches
bash toolbox/rollout.sh "192.168.1.26:kitchen 192.168.1.27:kitchenacc" "192.168.1.28:diningroom"
```

## Lessons learned from a 30-device fleet

- **Standard ESP8266 builds support `IF/ELSE` in rules** (checked on 16.1.0). That used to be the main reason for custom builds.
- **Tuya dimmers:** newer firmware owns the serial port, so `SerialSend5` boot rules stop working. Use `TuyaSend4 4,1` with `delay 50`.
- **After a reset, `/cm` HTTP commands are blocked** unless they come from the device's own page (referer check). The builds set `SetOption128 1` so tools and integrations keep working.
- **Device groups use multicast**, which often doesn't cross mesh Wi-Fi nodes. That gives you lag and then a burst. Sync those lights in Home Assistant instead.
- **Rules don't block built-in multi-press actions**: 4 presses still opens Tasmota's Wi-Fi manager.
- **Garage door openers:** if the wall-button input misbehaves (cold weather!), wire the relay across the opener's own panel button instead.

## Support Information

- Tasmota documentation: https://tasmota.github.io/docs
- Compile-time options used here: [`my_user_config.h`](https://github.com/arendst/Tasmota/blob/development/tasmota/my_user_config.h) (`USER_TEMPLATE`, `USER_RULE1`, `USER_BACKLOG`, …)
- Issues and ideas for this project: [GitHub Issues](https://github.com/coolas21/Tasmota-Fleet/issues)

## Credits

- [Tasmota](https://github.com/arendst/Tasmota) by Theo Arends and the Tasmota team. This project only builds it.
- [TasmoCompiler](https://github.com/benzino77/tasmocompiler) for showing how friendly custom builds can be.
- [PlatformIO](https://platformio.org/) and [Home Assistant](https://www.home-assistant.io/).

## License

This project is licensed under the [MIT License](LICENSE). Tasmota itself, downloaded at build time, is [GPL-3.0](https://github.com/arendst/Tasmota/blob/development/LICENSE.txt). Tasmota is a project of Theo Arends; Tasmota Fleet is an independent project and not affiliated with it.
