# Toolbox

Tools for running a whole Tasmota fleet with the [Tasmota Builder](../tasmota_builder/) app.
They run anywhere that can reach your devices and `/share` (e.g. the Terminal & SSH app).

| Tool | What it does |
|---|---|
| `backup.sh <ip...>` | Saves each device's config (`.dmp`) and rules to `backups/<date>/`. Run it first |
| `make_device.py <ip...>` | Reads a **live, working** device and writes `/share/tasmota_build/devices/<topic>.h`: Wi-Fi, MQTT, topic, names, template, GPIOs, rules, timers, static IP, key settings |
| `deploy.py <ip> <name>` | Installs `out/<name>.bin[.gz]` over Wi-Fi (ESP8266 goes through `tasmota-minimal` automatically, ESP32 through safeboot) and waits until it's running |
| `rollout.sh "ip:name ip:name" "ip:name" ...` | Installs in batches (parallel inside a batch, one batch after another), then sets `SetOption65`/`SetOption128` and prints each version |

`/share` is usually mounted *noexec*, so run the shell tools with `bash toolbox/…`.

The settings files and builds contain your **Wi-Fi and MQTT passwords**. Never commit them.
