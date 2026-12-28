# Home Assistant App: Tasmota Builder

## How it works

1. You make one settings file per device in `/share/tasmota_build/devices/<topic>.h`
   with [`toolbox/make_device.py`](https://github.com/coolas21/Tasmota-Fleet/blob/main/toolbox/make_device.py).
   It reads the live device and writes a Tasmota `user_config_override.h`.
   The first line, `// ENV: tasmota | tasmota32 | tasmota32c3`, picks the build.
2. **Start** this app. It downloads the Tasmota source tag in
   `/share/tasmota_build/version` (default `v16.1.0`) on the first run, then builds every
   device file (or only those listed in the **Only these devices** option).
3. Results go to `/share/tasmota_build/out/<topic>.bin.gz` (ESP8266) or `.bin` (ESP32),
   with `status.txt` and per-device logs in `/share/tasmota_build/logs/`.
4. Install them with `toolbox/deploy.py` / `toolbox/rollout.sh`.

The first run downloads PlatformIO toolchains (~10 minutes, cached in
`/share/tasmota_build/pio`). After that a device takes ~2 min (ESP8266) to ~3 min (ESP32)
on a 4-core x86 machine.

## Folder layout

```
/share/tasmota_build/
  version          Tasmota tag to build, e.g. v16.1.0
  devices/*.h      one settings file per device  (private: contains passwords)
  out/             built firmware + status.txt   (private: contains passwords)
  logs/            build logs per device
  src/  pio/       Tasmota source and toolchains (cache)
```

## Configuration

| Option | Description |
|---|---|
| `only` | Comma-separated device names to build. Empty = all |

## Flashing a new chip over USB (v1.1.0)

Plug a USB-serial flasher (CH340/CP210x) into the Home Assistant machine, set the
**flash** option to a device name (`out/<name>.factory.bin` must exist; the build makes it
for ESP32 targets) and **flash_port** (e.g. `/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0`),
then start the app. It erases the chip and writes the full image. Clear `flash` afterwards to
go back to building.

Tips from real use:

- **No power on a USB-C port?** Many cheap USB-C flasher boards lack the 5.1 kΩ CC resistors,
  so USB-C hosts never switch power on. Use a hub or a USB-A to USB-C cable.
- **ESP32-C3 modules:** hold the flasher's **IO0/BOOT** button while flashing starts. The C3
  enters download mode through GPIO9, which the auto-reset circuit doesn't drive.
- A new chip has a new MAC: in Home Assistant, remove the old device, clear its retained
  discovery (`tasmota/discovery/<OLDMAC>/config` and `/sensors`, empty + retained) or HA
  reports two devices sharing a topic and won't add the new relay, then rename the new
  entities to the old names.

## Notes

- Only `amd64` is listed because that's what it's been tested on. PlatformIO also runs on `aarch64`.
- Tasmota variants other than `tasmota`, `tasmota32` and `tasmota32c3` work if you put
  their environment name on the `// ENV:` line (e.g. `tasmota32-bluetooth`).
- Settings stored in the device's filesystem (Berry scripts, `autoexec.be`) are not part of
  the build; a reset doesn't erase them anyway.
