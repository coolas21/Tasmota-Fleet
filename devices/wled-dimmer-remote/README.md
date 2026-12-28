# WLED dimmer remote (under-cabinet lighting)

A Treatlife **DS01 Wi-Fi dimmer** in the wall that **doesn't dim anything**. Instead:

- its **slider** runs a **WLED** strip under the kitchen cabinets: bottom of the slider = strip
  off, then bands of the slider pick **red → teal → magenta → warm white**
- its **on/off** switches the **ceiling lights** on a separate switch, through a Tasmota
  device group, so it works even when Home Assistant is down

It feels like a normal dimmer, but it's really a scene selector. Nothing needs to be wired
to the dimmer's load terminal.

## Template and TuyaMCU

```
Template {"NAME":"DS01 Dimmer","GPIO":[0,2272,0,2304,0,0,0,0,0,0,0,0,0,0],"FLAG":0,"BASE":54}
Module 0
Backlog TuyaMCU 11,1; TuyaMCU 21,2; DimmerRange 150,1000
```

- `TuyaMCU 11,1` is the dimmer's on/off ("relay"), `21,2` the brightness.
- **Keep the on/off mapping** even with nothing on the load: without a power channel Tasmota has no
  light, so there's no `Dimmer#State` event for the rules and no power to share with the
  ceiling switch.
- `DimmerRange 150,1000` sets where the slider percentages fall. The colour bands below are
  tuned to it, so if you change the range, re-check the bands.

## Rules

```
Rule1
 on system#boot do backlog delay 50; TuyaSend4 4,1 endon

Rule2
 ON Dimmer#State<28 do publish wled/kitchen 0 endon
 ON Dimmer#State>29 do publish wled/kitchen 255 endon

Rule3
 ON Dimmer#State<58 do publish wled/kitchen/col #88000B break
 ON Dimmer#State<73 do publish wled/kitchen/col #00FFC8 break
 ON Dimmer#State<87 do publish wled/kitchen/col #FF00FF break
 ON Dimmer#State>88 do publish wled/kitchen/col #FFF2A1 endon

Backlog Rule1 1; Rule2 1; Rule3 1
```

- **Rule1** puts the DS01's MCU into the right dimmer mode at boot (data point 4 = 1).
  On old Tasmota (11.x) this was `SerialSend5 55AA00060005040400010114`; on **12+ the Tuya driver
  owns the serial port**, so use `TuyaSend4 4,1` with a short delay.
- **Rule2** turns the strip off below ~28 % and on above ~29 %.
- **Rule3** picks the colour. `break` stops at the first match, so the order matters.
- `wled/kitchen` is the WLED device's MQTT topic (WLED → Config → Sync Interfaces → MQTT,
  "Device Topic"). WLED accepts `0`/`255` on the base topic and `#RRGGBB` on `/col`.

## Ceiling lights on the dimmer's on/off (device group)

On the dimmer **and** the ceiling-light switch:

```
Backlog SetOption85 1; DevGroupName1 kitchen
```

Now the dimmer's on/off (and the wall switch) keep the ceiling lights in step, switch to switch
over the LAN with no broker needed. `DevGroupStatus` shows the members and whether messages
need resending. Device groups use multicast: keep members on the **same access point**, or sync them
in Home Assistant instead (see [light-switch](../light-switch/)).

## Home Assistant

Nothing special: the Tasmota integration finds the dimmer. Most people won't use it from HA at all;
it's the wall control for the strip.
