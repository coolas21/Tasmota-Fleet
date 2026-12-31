# Garage door opener

Open, close and **stop** a garage door from Home Assistant (and HomeKit), with real
**Open / Closed / Opening / Closing / Stopped** states from two reed switches.
It works with any opener that has a push-button input. Optional **cat door**: open a few
inches and stop, so pets can get in and out.

Three of these have run a house's doors through hurricane power flickers and cold winters.

## Photos

| | |
|---|---|
| ![Controller: ESP32, relay and 5 V buck converter on a 3D-printed mount](images/controller.jpg) | ![Bench build: relay boards on 3D-printed bases](images/bench-build.jpg) |
| **The controller.** ESP32 dev board, a 1-channel relay and a 5 V buck converter on a 3D-printed mount. | **On the bench.** Relay boards on printed bases before going up. |
| ![The first version wired next to a Craftsman opener](images/installed-wiring.jpg) | ![Finished install in project boxes on the ceiling](images/installed-overview.jpg) |
| **Version 1, in the wild.** Loose boards and a PIR sensor hanging off the opener. It worked, but it's why the printed mounts exist. | **Finished.** Everything in project boxes on the ceiling next to the opener. |

## Parts

- ESP32 dev board (ESP8266 works too, see below) + 5 V supply
- 1-channel relay module (dry contact: COM/NO) wired across the opener's button
- 2 magnetic reed switches (normally open): one that closes when the door is **fully open**,
  one when it's **fully closed**
- 10 kΩ – 22 kΩ resistor (relay pin pull-down)

## Wiring (ESP32)

```
GPIO13  Switch1  "open" reed switch   -> other side to GND
GPIO14  Switch2  "closed" reed switch -> other side to GND
GPIO19  Relay1   relay IN             + 10k-22k pull-down GPIO19 -> GND
relay COM / NO   across the opener's push-button (or its panel button, see below)
```

**Pick the relay pin carefully.** Some ESP32 pins (GPIO0, 2, 5, 12, 15) wiggle or float
while the chip boots, so a power flicker can press the button and **open the door**.
GPIO19 plus the pull-down holds the relay off at every boot. Test this: flick the power
a few times and make sure the door never moves.

## Template

```
Template {"NAME":"GarageDoor","GPIO":[1,1,1,1,1,1,1,1,1,160,161,1,0,1,1,224,0,1,1,1,0,1,1,1,0,0,0,0,1,1,1,1,1,0,0,1],"FLAG":0,"BASE":1}
Module 0
```

ESP8266 version (relay GPIO5, sensors GPIO4/GPIO13; GPIO5 stays quiet at boot on the ESP8266):

```
Template {"NAME":"GarageDoor","GPIO":[0,0,0,0,160,224,0,0,0,161,0,0,0,0],"FLAG":0,"BASE":18}
```

## Settings

```
Backlog PulseTime1 5; SwitchMode1 2; SwitchMode2 2; SetOption0 0; PowerOnState 0; SetOption151 0
```

- `PulseTime1 5` makes every press 0.5 s, like a finger. Some openers ignore 0.2 s.
- `PowerOnState 0` keeps the relay off after a restart, and `SetOption0 0` stops it remembering "on".
- `SetOption151 0` turns Matter off. You don't need it with Home Assistant.

## Rules

```
Rule1
 ON Switch1#Boot DO var1=%value% ENDON
 ON Switch2#Boot DO var2=%value% ENDON
 ON Mqtt#connected DO IF (var1==1) publish stat/%topic%/T open; DELAY 30; event Opened ENDIF ENDON
 ON Mqtt#connected DO IF (var2==1) publish stat/%topic%/T close; DELAY 30; event Closed ENDIF ENDON
 ON Mqtt#connected DO IF ((var1==0) and (var2==0)) delay 30; event Opening ENDIF ENDON
 ON EVENT#OPEN do power1 %var2% ENDON
 ON EVENT#CLOSE do power1 %var1% ENDON

Rule2
 ON event#Opened do backlog var1 1; var2 0; ruletimer1 0; publish2 stat/%topic%/S Open ENDON
 ON event#Closed do backlog var1 0; var2 1; ruletimer1 0; publish2 stat/%topic%/S Closed ENDON
 ON event#Opening do backlog publish stat/%topic%/T open; var1 0; var2 0; ruletimer1 20; publish2 stat/%topic%/S Opening ENDON
 ON event#Closing do backlog publish stat/%topic%/T close; var1 0; var2 0; ruletimer1 20; publish2 stat/%topic%/S Closing ENDON
 ON event#Stopped do backlog var1 1; var2 0; ruletimer1 0; publish2 stat/%topic%/S Stopped ENDON

Rule3
 ON Switch1#State=1 do event Opened ENDON
 ON Switch2#State=1 do event Closed ENDON
 ON Switch1#State=0 do event Closing ENDON
 ON Switch2#State=0 do event Opening ENDON
 ON rules#timer=1 DO event Stopped ENDON

Backlog Rule1 1; Rule2 1; Rule3 1
```

How it works:

- **OPEN** only presses the button if the door is closed (`power1 %var2%`), and
  **CLOSE** only if it's open, so repeated commands can't reverse a moving door.
- A reed switch letting go means the door started moving (Opening / Closing).
- If neither switch is reached within 20 s (`ruletimer1 20`, set it to a bit more than
  your door's travel time), the state becomes **Stopped**: stopped part-way, or blocked.
- State is published **retained** (`publish2`), so HA has the right state right after it
  restarts.
- `IF` works in rules on the standard Tasmota builds since 16.x (ESP8266 too). Older ESP8266
  releases needed a custom build.

## Home Assistant

```yaml
mqtt:
  cover:
    - name: "Garage Door"
      unique_id: garage_door_1
      device_class: garage
      state_topic: "stat/GarageDoor/S"
      state_open: "Open"
      state_closed: "Closed"
      state_opening: "Opening"
      state_closing: "Closing"
      state_stopped: "Stopped"
      command_topic: "cmnd/GarageDoor/EVENT"
      payload_open: "open"
      payload_close: "close"
      availability_topic: "tele/GarageDoor/LWT"
      payload_available: "Online"
      payload_not_available: "Offline"
```

Replace `GarageDoor` with your device's topic. HA's built-in MQTT cover has no
"stop" in HomeKit; if you need a real Stopped tile in Apple Home, use a template cover
or a custom cover integration on top of these topics.

## Cat door (optional)

`cat_door.be` adds a `CatDoor <ms>` command: press (open), release after 230 ms, then press
again at 1450 ms to stop the door a few inches up. All the timing runs on one Berry clock,
so the Opening event from the sensor can't cut the pause short.

1. Upload `cat_door.be` to the device's file system (Tools → Manage File system).
2. Create `autoexec.be` with the single line `load('cat_door.be')`.
3. Add to Rule2: `ON EVENT#CAT DO IF (var2==1) CatDoor 1450 ENDIF ENDON` (only from closed).
4. Tune the 1450 ms to your door's speed. Trigger it with `cmnd/<topic>/EVENT CAT`,
   for example from an HA automation at sunrise.

Afterwards the door sits between the two sensors, so it shows **Stopped**. That's expected.

## Gotcha: the wall-button input stops working in the cold

Some openers (e.g. VEVOR, board ELTRDC10BB) read their **wall-button terminal** as an
analog/smart input. In the cold it misreads a press as **"light"**, even with a new
button or the pins shorted by hand. The **OSC button on the opener's own panel**
always works, because it's a plain contact.

Fix: solder the relay's two wires across the **OSC tact switch** on the panel board (find the
pair of legs that only beep on continuity while OSC is pressed; one is usually ground). Each
relay pulse is now a real OSC press: open → stop → close, so a pulse while the door is
moving stops it. Unplug the opener first.
