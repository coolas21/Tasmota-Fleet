# BLE scene remote

Cheap **eWeLink Bluetooth remotes** (R5 six-button, S-MATE2) control a whole bedroom
with **no hub**. An ESP32 running Tasmota listens for the remotes, and each button runs a
scene:

| Button | Does |
|---|---|
| 1 | Toggle the ceiling light (by MQTT) |
| 2 | Toggle the fan's light |
| 3 | **Everything off**: ceiling, bed lamps, fan light, bathroom |
| 4 | Bed lamps **blue** night light |
| 5 | Toggle the fan |
| 6 | Toggle this device's own LED strip (teal) |

## Parts

- An ESP32 (classic ESP32; the Bluetooth build is ESP32-only)
- One or more eWeLink BLE remotes (R5 or S-MATE2)
- Optional: an LED strip on the same ESP32 (here it's relay/light 7)

## Firmware

Use the **bluetooth** variant of Tasmota32 (`tasmota32-bluetooth.bin`, or `// ENV: tasmota32-bluetooth`
with the [Tasmota Builder](../../tasmota_builder/)).

The remote decoding is done by **Flobul's Berry driver**:
**https://github.com/Flobul/Tasmota-eWeLinkRemote**. Install it as described there (upload
`ewe_remote.be`), then pair each remote button to a relay number in its web page. Each
**button press toggles a relay** (Power1–6). Those relays don't need to be wired to anything;
they're just triggers for the rules below.

## Template

Six relays on spare pins (GPIO17–22) act as virtual buttons:

```
Template {"NAME":"ESP32-DevKit","GPIO":[1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,0,224,225,226,227,228,229,1,0,0,0,0,1,1,1,1,1,0,0,1],"FLAG":0,"BASE":1}
Module 0
```

## Rules

```
Rule1
 ON System#Boot DO backlog delay 20; br load('ewe_remote.be') ENDON
 ON Mqtt#Disconnected DO event mqd=%var15% ENDON
 ON Wifi#Disconnected DO event mqd=%var15% ENDON
 ON event#mqd<1 DO backlog var15 1; ruletimer8 120 ENDON
 ON Mqtt#Connected DO backlog var15 0; ruletimer8 0 ENDON
 ON rules#timer=8 DO restart 1 ENDON

Rule2
 ON Power1#State=1 DO publish cmnd/Bedroom_light/POWER TOGGLE ENDON
 ON Power2#State=1 DO publish cmnd/bedfan/POWER2 Toggle ENDON
 ON Power3#State=1 DO backlog power7 0; publish cmnd/Bedroom_light/POWER 0; publish cmnd/bedlamps/POWER 0; publish cmnd/bedfan/POWER2 0; publish cmnd/BathDimmer/POWER 0; publish cmnd/BathSwitch/POWER 0 ENDON

Rule3
 ON Power4#State=1 DO backlog publish cmnd/bedlamps/Color #0000FF; publish cmnd/bedlamps/POWER ON ENDON
 ON Power5#State=1 DO publish cmnd/bedfan/POWER Toggle ENDON
 ON Power6#State=1 DO backlog Color #00FFC8; Power7 toggle ENDON

Backlog Rule1 1; Rule2 1; Rule3 1
```

- Change the topics (`Bedroom_light`, `bedfan`, `bedlamps`, …) to your own devices'.
- `bedlamps` here is a **group topic** set on both bed lamps (`GroupTopic2 bedlamps`), so one
  publish switches both.
- The last five lines of Rule1 are the same self-restart rule as the [light switch](../light-switch/).

## Watch out: Bluetooth can come back "deaf"

After some restarts the ESP32's Bluetooth hears almost nothing (about 1 advert in 5 seconds instead of
~25 a second, because phones, watches and TVs advertise constantly), so remote presses are missed.
A plain `Restart 1` fixes it. To catch it automatically, add this health report to the driver's
class `init()` (a 5-minute cron), count adverts in its BLE callback, and let Home Assistant restart
the device when they drop:

```berry
# in init():
self.adv_count = 0
self.last_adv = tasmota.millis()
tasmota.add_cron("0 */5 * * * *", /-> self.ble_watchdog(), "ewe_wd")

# first lines of the BLE callback:
self.adv_count += 1
self.last_adv = tasmota.millis()

# new method:
def ble_watchdog()
    import mqtt
    var quiet = (tasmota.millis() - self.last_adv) / 1000
    mqtt.publish("tele/BedLED/BLE", format('{"adv":%i,"quiet":%i,"uptime":%i}', self.adv_count, quiet, tasmota.millis() / 1000))
end
```

Home Assistant restarts the device (`cmnd/BedLED/Restart 1`) when:

- nothing has arrived on `tele/BedLED/BLE` for 5+ minutes, or
- `quiet` is over 1800 s, or
- two reports in a row (same boot, uptime ≥ 600 s) average **< 1 advert/s**.

Use `.get()` on the report's attributes in templates: they can be missing right after an HA
restart.
