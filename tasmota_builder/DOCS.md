# Home Assistant App: Tasmota Builder

## How it works

1. You make one settings file per device in `/share/tasmota_build/devices/<topic>.h`
   with [`tools/make_device.py`](https://github.com/coolas21/Tasmota-Fleet/blob/main/tools/make_device.py).
   It reads the live device and writes a Tasmota `user_config_override.h`.
   The first line, `// ENV: tasmota | tasmota32 | tasmota32c3`, picks the build.
2. **Start** this app. It downloads the Tasmota source tag in
   `/share/tasmota_build/version` (default `v16.1.0`) on the first run, then builds every
   device file (or only those listed in the **Only these devices** option).
3. Results go to `/share/tasmota_build/out/<topic>.bin.gz` (ESP8266) or `.bin` (ESP32),
   with `status.txt` and per-device logs in `/share/tasmota_build/logs/`.
4. Install them with `tools/deploy.py` / `tools/rollout.sh`.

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

## Notes

- Only `amd64` is listed because that's what it's been tested on. PlatformIO also runs on `aarch64`.
- Tasmota variants other than `tasmota`, `tasmota32` and `tasmota32c3` work if you put
  their environment name on the `// ENV:` line (e.g. `tasmota32-bluetooth`).
- Settings stored in the device's filesystem (Berry scripts, `autoexec.be`) are not part of
  the build; a reset doesn't erase them anyway.
