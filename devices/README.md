# Device library

Each folder is one device you can build on its own: what it does, parts, wiring,
the **template**, the **rules** and **settings** to paste into the Tasmota console,
the Home Assistant side, and the things that went wrong along the way.

| Device | What it does | Chip |
|---|---|---|
| [Garage door opener](garage-door-opener/) | Open / close / **stop** any opener from HA and HomeKit with real Open, Closed, Opening, Closing and **Stopped** states. Optional "cat door" (opens a few inches and stops) | ESP32 or ESP8266 + relay + 2 reed switches |
| [Light switch](light-switch/) | Treatlife SS01S wall switch: tap to toggle, **double-press to control a second light anywhere** over MQTT, self-restart if Wi-Fi drops. Also the ESP8266 → ESP32-C3 chip swap | ESP8266 / ESP32-C3 |
| [WLED dimmer remote](wled-dimmer-remote/) | A Tuya wall dimmer that **runs WLED under-cabinet lights**: slider position picks off / colours; its on/off switches the ceiling lights through a device group | Treatlife DS01 (TuyaMCU) |
| [BLE scene remote](ble-scene-remote/) | Cheap **eWeLink Bluetooth remotes** (R5 / S-MATE2) trigger lights, a fan and an "everything off" scene, no hub | ESP32 (bluetooth build) |

Every device also works with the [Tasmota Builder](../tasmota_builder/): once it's set up
and working, `toolbox/make_device.py <ip>` turns it into its own base firmware.

**Safety first:** most of these are mains-powered. Power off at the breaker before opening
anything.
