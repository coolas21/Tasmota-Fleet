# Light switch (Treatlife SS01S)

A single-gang Wi-Fi wall switch running Tasmota:

- tap toggles the light
- **double-press controls a second light anywhere** (e.g. the porch switch double-press
  turns the shop lights on or off)
- it **restarts itself** if Wi-Fi or MQTT is down for 2 minutes
- optional sunset on / bedtime off timers that keep working without Home Assistant

It also covers swapping the original ESP8266 for an **ESP32-C3** and replacing the power
capacitor, which fixed switches that rebooted all day.

## Template

Original ESP8266 board:

```
Template {"NAME":"TL SS01S Swtch","GPIO":[0,0,0,0,288,576,0,0,224,32,0,0,0,0],"FLAG":0,"BASE":18}
Module 0
```

After swapping in an ESP32-C3 module (same pins brought out to the switch board):

```
Template {"NAME":"TL SS01S Swtch","GPIO":[1,1,1,0,224,32,0,1,1,1,1,1,1,0,0,0,0,0,288,576,1,1],"FLAG":0,"BASE":1}
Module 0
```

## Settings

```
Backlog SetOption1 1; SetOption13 0; SetOption65 0; SetOption128 1; Timezone 99; TimeStd 0,1,11,1,2,-300; TimeDst 0,2,3,1,2,-240; Latitude <lat>; Longitude <lon>
```

- `SetOption1 1` turns off Tasmota's built-in multi-press actions (4 presses = Wi-Fi manager,
  holding 40 s = factory reset) on a switch that people press all the time. **Rules don't block
  those built-in actions; only this does.**
- `SetOption65 0` keeps "7 quick power cycles = reset to defaults". With a
  [base firmware](../../tasmota_builder/) that brings the switch straight back. Use `1` if you'd
  rather disable it.
- Timezone lines are US Eastern; Latitude/Longitude are only needed for sunset timers.
- **Static IP** (`IPAddress1-4`) helps these connect faster after a power cut:
  `Backlog IPAddress1 192.168.1.30; IPAddress2 <gateway>; IPAddress3 255.255.255.0; IPAddress4 <dns>`

## Rules

```
Rule1
 ON button1#state=2 DO Power1 2 ENDON
 ON button1#state=11 DO publish cmnd/<other-light-topic>/POWER1 2 ENDON

Rule2
 ON Mqtt#Disconnected DO event mqd=%var15% ENDON
 ON Wifi#Disconnected DO event mqd=%var15% ENDON
 ON event#mqd<1 DO backlog var15 1; ruletimer8 120 ENDON
 ON Mqtt#Connected DO backlog var15 0; ruletimer8 0 ENDON
 ON rules#timer=8 DO restart 1 ENDON

Backlog Rule1 1; Rule2 1
```

- **Rule1:** a single press toggles this switch; a **double press** toggles another Tasmota
  device by MQTT. Use `publish cmnd/...` rather than `WebSend`: a sleeping target answers
  WebSend slowly, MQTT is instant.
- **Rule2:** if Wi-Fi or MQTT is gone for **2 minutes**, it restarts. `var15` makes sure repeated
  "disconnected" events don't keep pushing the timer back, so the restart really happens.
  After a router or broker outage you'll see a wave of restarts. That's intended.

Optional timers (sunset + 15 min on, 10:30 pm off):

```
Backlog Timers 1; Timer1 {"Enable":1,"Mode":2,"Time":"00:15","Window":0,"Days":"1111111","Repeat":1,"Output":1,"Action":1}; Timer2 {"Enable":1,"Mode":0,"Time":"22:30","Window":0,"Days":"1111111","Repeat":1,"Output":1,"Action":0}
```

## Keeping two or three outdoor lights together

Tasmota **device groups** (`SetOption85 1` + `DevGroupName`) sync switches directly, but they
use **multicast, which often doesn't cross mesh Wi-Fi nodes**. You get lag, then everything
firing at once (check `DevGroupStatus` for resend counts). If your switches are on different
access points, turn groups off and sync in Home Assistant instead:

```yaml
automation:
  - alias: "Outside lights - keep together"
    mode: queued
    trigger:
      - platform: state
        entity_id: [light.driveway, light.back_yard, light.shop_ext]
        to: ["on", "off"]
        not_from: ["unavailable", "unknown"]
    action:
      - variables:
          others: >-
            {{ ['light.driveway','light.back_yard','light.shop_ext'] | reject('eq', trigger.entity_id)
               | reject('is_state', trigger.to_state.state) | reject('is_state','unavailable') | list }}
      - condition: template
        value_template: "{{ others | count > 0 }}"
      - service: "light.turn_{{ trigger.to_state.state }}"
        target:
          entity_id: "{{ others }}"
```

It only commands lights that don't already match, so it can't loop.

## Fixing a switch that reboots all day

Symptoms: thousands of restarts (`Status 1` → `BootCount`), constant MQTT drops even with
good signal, and eventually **corrupted settings** (location -0.000001, timers that make no sense,
rules switched off). The cause was a **bulging electrolytic capacitor** on the power board.

1. Breaker off. Replace the capacitor with a good low-ESR one of the same value and the same or a
   higher voltage.
2. While it's open, swap the ESP8266 module for an **ESP32-C3** module (e.g. ESP-C3F) if you like:
   it's more robust and has more room.
3. Flash a new chip on a USB flasher. Tips:
   - Many cheap USB-C flashers have **no power on a USB-C port** (missing CC resistors). Use a hub or a
     USB-A to USB-C cable.
   - On ESP32-C3, **hold IO0/BOOT** while flashing starts.
4. Don't copy settings from the old board if they're corrupted. Start from the template and rules here.

A new chip has a new MAC, so in Home Assistant remove the old device and clear its retained discovery
(`tasmota/discovery/<OLDMAC>/config` and `/sensors`, empty + retained). Otherwise HA says two devices
share the topic and won't add the new relay.
