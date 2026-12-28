#!/bin/bash
# Roll custom builds out in batches. Each argument is one batch of "ip:name" pairs;
# devices inside a batch are installed in parallel, batches run one after another.
#   bash toolbox/rollout.sh "192.168.1.25:frontdoor 192.168.1.24:driveway" "192.168.1.26:kitchen"
# After each device: SetOption65 0 (7 quick power cycles = reset to the built-in
# defaults; set POWER_CYCLE_RESET=0 to keep it disabled) and SetOption128 1.
T=$(cd "$(dirname "$0")" && pwd)
PCR=${POWER_CYCLE_RESET:-1}
for batch in "$@"; do
  echo "=== batch: $batch  $(date +%T)"
  for d in $batch; do python3 -I "$T/deploy.py" "${d%%:*}" "${d##*:}" & sleep 2; done; wait
  for d in $batch; do ip=${d%%:*}
    [ "$PCR" = 1 ] && so65=0 || so65=1
    curl -s -m6 "http://$ip/cm?cmnd=SetOption65%20$so65" >/dev/null
    curl -s -m6 "http://$ip/cm?cmnd=SetOption128%201" >/dev/null
    v=$(curl -s -m8 "http://$ip/cm?cmnd=Status%202" | python3 -c "import sys,json;print(json.load(sys.stdin)['StatusFWR']['Version'])" 2>/dev/null)
    echo "$ip ${v:-NO ANSWER}"
  done
done
echo "=== done $(date +%T), leftover temp files: $(ls "${HA_WWW:-/homeassistant/www}" | grep -c '^fw_')"; true
