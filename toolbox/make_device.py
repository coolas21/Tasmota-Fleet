#!/usr/bin/env python3
"""Make /share/tasmota_build/devices/<topic>.h for a live Tasmota device.

  python3 -I make_device.py <device-ip> [more IPs...]

Everything is read from the device: settings via HTTP commands; the Wi-Fi and
MQTT passwords from its config backup (/dl, decoded locally). The passwords are
written only into the device file (chmod 600), never printed.
The file sets compile-time defaults, so they apply on install AND after any
factory reset: Wi-Fi, MQTT, topic, name, template, GPIOs, rules, key settings.
"""
import json, os, re, sys, urllib.request, urllib.parse

OUT = "/share/tasmota_build/devices"


def cmd(ip, c):
    with urllib.request.urlopen(f"http://{ip}/cm?cmnd=" + urllib.parse.quote(c), timeout=10) as r:
        return json.loads(r.read().decode(errors="replace"))


def secrets(ip):
    with urllib.request.urlopen(f"http://{ip}/dl", timeout=15) as r:
        x = bytearray(r.read())
    for i in range(2, len(x)):
        x[i] ^= (0x5A + i) & 0xFF
    i = x.find(b"http")                       # text pool starts with the OTA URL
    pool = [p.decode(errors="replace") for p in x[i:i + 900].split(b"\0")]
    names = ["ota", "p1", "p2", "p3", "ssid1", "ssid2", "pwd1", "pwd2", "host", "syslog", "webpwd",
             "cors", "mqtthost", "mqttclient", "mqttuser", "mqttpwd"]
    return dict(zip(names, pool))


def q(s):                                     # C string literal
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main(ip):
    st = cmd(ip, "Status 0")
    S, FW, NET, MQ = st["Status"], st["StatusFWR"], st["StatusNET"], st["StatusMQT"]
    hw = FW.get("Hardware", "")
    env = "tasmota32c3" if "C3" in hw else ("tasmota32" if hw.startswith("ESP32") else "tasmota")
    topic = S["Topic"]
    sec = secrets(ip)
    tmpl = cmd(ip, "Template")
    tmpl.pop("ARCH", None)
    bl = []                                   # USER_BACKLOG commands

    # GPIOs set on top of the template (pins the template leaves user-configurable)
    g = cmd(ip, "Gpio")
    for pin, v in g.items():
        if not isinstance(v, dict):           # {"GPIO":"Not supported"} = template has no free pins
            continue
        for k, val in v.items():              # ESP8266 {"160":"Switch1"}, ESP32 {"Switch1":160}
            code = int(k) if str(k).isdigit() else (val if isinstance(val, int) else 0)
            if code > 1:
                bl.append(f"{pin} {code}")

    def opt(c, default, fmt=lambda v: v):
        r = cmd(ip, c)
        v = list(r.values())[0]
        if isinstance(v, dict):               # e.g. PulseTime {"Set":4,...}; Sleep {"50":{"Active":..}}
            v = v["Set"] if "Set" in v else re.match(r"\d+", list(v.keys())[0]).group(0)
        elif isinstance(v, str) and c == "Sleep":
            v = re.match(r"\d+", v).group(0)
        if str(v) != str(default):
            bl.append(f"{c} {fmt(v)}")

    opt("PowerOnState", 3)
    for n in range(1, 5):
        opt(f"PulseTime{n}", 0)
    for n in range(1, 9):
        opt(f"SwitchMode{n}", 0)
    opt("SwitchTopic", "0"); opt("ButtonTopic", "0")
    for so, d in ((0, "ON"), (1, "OFF"), (4, "OFF"), (11, "OFF"), (13, "OFF"), (19, "OFF"), (20, "OFF"),
                  (30, "OFF"), (56, "OFF"), (73, "OFF"), (85, "OFF"), (114, "OFF")):
        opt(f"SetOption{so}", d, lambda v: 1 if v == "ON" else 0)
    bl.append("SetOption65 0")                # 7 quick power cycles = reset to these built-in defaults (user's choice)
    bl.append("SetOption128 1")               # allow HTTP commands without the web-page referer check
    opt("Sleep", 50); opt("TelePeriod", 300); opt("LedState", 1); opt("PowerRetain", "OFF", lambda v: 1 if v == "ON" else 0)
    ip1 = cmd(ip, "IPAddress1").get("IPAddress1", "")
    if not ip1.startswith("0.0.0.0"):             # static IP set on the device: keep it (faster connect)
        for n in (1, 2, 3, 4):
            v = cmd(ip, f"IPAddress{n}").get(f"IPAddress{n}", "").split(" ")[0]
            bl.append(f"IPAddress{n} {v}")
    tz = cmd(ip, "Timezone")["Timezone"]
    bl.append(f"Timezone {tz}")
    if str(tz) == "99":
        for c in ("TimeStd", "TimeDst"):
            v = cmd(ip, c)[c]
            bl.append(f"{c} {v['Hemisphere']},{v['Week']},{v['Month']},{v['Day']},{v['Hour']},{v['Offset']}")
    for c in ("Latitude", "Longitude"):
        bl.append(f"{c} {cmd(ip, c)[c]}")
    for n in range(1, 5):
        v = cmd(ip, f"DevGroupName{n}").get(f"DevGroupName{n}", "")
        if v:
            bl.append(f"DevGroupName{n} {v}")
    dgs = cmd(ip, "DevGroupShare").get("DevGroupShare")
    so85 = cmd(ip, "SetOption85").get("SetOption85") == "ON"     # only matters when device groups are on
    if so85 and isinstance(dgs, dict) and (dgs.get("In"), dgs.get("Out")) != ("FFFFFFFF", "FFFFFFFF"):
        bl.append(f"DevGroupShare 0x{dgs['In']},0x{dgs['Out']}")
    for n in range(2, 5):
        v = cmd(ip, f"GroupTopic{n}").get(f"GroupTopic{n}", "")
        if v and v not in ("tasmotas",):
            bl.append(f"GroupTopic{n} {v}")
    tuya = cmd(ip, "TuyaMCU").get("TuyaMCU")
    if isinstance(tuya, list):
        for t in tuya:
            bl.append(f"TuyaMCU {t['fnId']},{t['dpId']}")
        d = cmd(ip, "DimmerRange")["DimmerRange"]
        bl.append(f"DimmerRange {d['Min']},{d['Max']}")
    tm = cmd(ip, "Timers")
    if tm.get("Timers") == "ON":
        bl.append("Timers 1")
    for k, v in tm.items():
        if k.startswith("Timer") and k != "Timers" and isinstance(v, dict) and v.get("Enable"):
            bl.append(f"{k} " + json.dumps(v, separators=(",", ":")))
    rules = {}
    for n in (1, 2, 3):
        r = cmd(ip, f"Rule{n}")[f"Rule{n}"]
        if r.get("Rules"):
            rules[n] = r["Rules"]
            bl.append(f"Rule{n} {1 if r['State'] == 'ON' else 0}")
    if len(bl) > 30:
        print(f"  note: {len(bl)} startup commands (Tasmota runs max 30 per backlog)")

    fn = os.path.join(OUT, topic + ".h")
    lines = [f"// ENV: {env}",
             f"// {S.get('DeviceName')} - {ip} - {hw} - made from the live device {FW.get('Version')}",
             "#ifndef _USER_CONFIG_OVERRIDE_H_", "#define _USER_CONFIG_OVERRIDE_H_", ""]
    def d(name, val):
        lines.extend([f"#undef {name}", f"#define {name} {val}"])
    d("STA_SSID1", q(sec["ssid1"])); d("STA_PASS1", q(sec["pwd1"]))
    if sec.get("ssid2"):
        d("STA_SSID2", q(sec["ssid2"])); d("STA_PASS2", q(sec["pwd2"]))
    d("WIFI_CONFIG_TOOL", "WIFI_RETRY")
    d("MQTT_HOST", q(MQ["MqttHost"])); d("MQTT_PORT", str(MQ["MqttPort"]))
    d("MQTT_USER", q(sec["mqttuser"])); d("MQTT_PASS", q(sec["mqttpwd"]))
    d("MQTT_TOPIC", q(topic))
    d("FRIENDLY_NAME", q(S["FriendlyName"][0]))
    d("DEVICE_NAME", q(S.get("DeviceName") or S["FriendlyName"][0]))
    d("USER_TEMPLATE", q(json.dumps(tmpl, separators=(",", ":"))))
    d("MODULE", "USER_MODULE")
    lines.append("#define DISABLE_REFERER_CHK")
    for n, r in rules.items():
        d(f"USER_RULE{n}", q(r))
    d("USER_BACKLOG", q(";".join(bl)))
    lines += ["", "#endif"]
    old = os.umask(0o077)
    open(fn, "w").write("\n".join(lines) + "\n")
    os.umask(old)
    os.chmod(fn, 0o600)
    print(f"{ip} {topic} -> {fn} ({env}, {len(bl)} startup commands, {len(rules)} rules)")


if __name__ == "__main__":
    for ip in sys.argv[1:]:
        try:
            main(ip)
        except Exception as e:
            print(f"{ip} FAILED: {e!r}")
