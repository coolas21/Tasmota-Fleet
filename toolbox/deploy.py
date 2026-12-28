#!/usr/bin/env python3
"""Install a built firmware on a device over Wi-Fi.

  python3 -I deploy.py <ip> <name>        (file: /share/tasmota_build/out/<name>.bin[.gz])

The file is copied to HA's www folder under a random name, served for the
download only, and deleted right after (it contains the Wi-Fi/MQTT passwords).
ESP8266: first the official minimal firmware (not enough room otherwise), then ours.
"""
import json, os, secrets, shutil, sys, time, urllib.parse, urllib.request

OUT = "/share/tasmota_build/out"
WWW = os.environ.get("HA_WWW", "/homeassistant/www")         # HA www folder as seen from where this runs
HA = os.environ.get("HA_LOCAL_URL", "http://homeassistant.local:8123/local/")   # how devices reach HA's www folder
MINIMAL = "http://ota.tasmota.com/tasmota/release/tasmota-minimal.bin.gz"


def cmd(ip, c, t=8):
    try:
        with urllib.request.urlopen(f"http://{ip}/cm?cmnd=" + urllib.parse.quote(c), timeout=t) as r:
            return json.loads(r.read().decode(errors="replace"))
    except Exception:
        return None


def ver(ip):
    d = cmd(ip, "Status 2")
    if d and d.get("Command") == "Unknown":
        return "minimal"
    f = (d or {}).get("StatusFWR")
    return f and f"{f.get('Version')} built {f.get('BuildDateTime')}"


def wait(ip, pred, tmo=300):
    t0 = time.time(); time.sleep(15)
    while time.time() - t0 < tmo:
        v = ver(ip)
        if v and pred(v):
            return v
        time.sleep(4)
    return None


def ota(ip, url):
    cmd(ip, f"OtaUrl {url}"); cmd(ip, "Upgrade 1")


def main(ip, name):
    src = next((os.path.join(OUT, name + e) for e in (".bin.gz", ".bin") if os.path.exists(os.path.join(OUT, name + e))), None)
    if not src:
        sys.exit(f"no build for {name}")
    v0 = ver(ip)
    esp8266 = src.endswith(".gz")
    if esp8266 and v0 != "minimal":
        ota(ip, MINIMAL)
        if wait(ip, lambda v: v == "minimal") is None:
            sys.exit(f"{ip}: did not reach minimal (was {v0})")
    tmp = f"fw_{secrets.token_hex(16)}" + (".bin.gz" if esp8266 else ".bin")
    dst = os.path.join(WWW, tmp)
    shutil.copy(src, dst); os.chmod(dst, 0o644)
    try:
        ota(ip, HA + tmp)
        v1 = wait(ip, lambda v: v != "minimal" and "safeboot" not in v and v != v0, 400)   # ours running (not minimal/safeboot)
    finally:
        time.sleep(5)
        os.remove(dst)
    print(f"{ip} {name}: {v0} -> {v1}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
