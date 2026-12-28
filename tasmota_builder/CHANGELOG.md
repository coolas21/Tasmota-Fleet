## 1.1.0

- Flash a new chip over USB from the Home Assistant machine (options `flash` and `flash_port`,
  uses esptool). ESP32 builds now also save the full `<name>.factory.bin`.
- `make_device.py`: keeps a device's static IP (IPAddress1-4); device-group share settings
  are only captured when device groups are on.

## 1.0.0

- First release: builds per-device Tasmota firmware (ESP8266, ESP32, ESP32-C3) with
  Wi-Fi, MQTT, template, rules and settings compiled in.
- Tested on a 27-device fleet with Tasmota 16.1.0, including a full factory-reset test.
