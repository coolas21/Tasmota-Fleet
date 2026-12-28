#!/bin/bash
# Back up config (.dmp) and rules of each device before changing anything.
#   bash toolbox/backup.sh 192.168.1.25 192.168.1.26 ...      -> backups/<date>/
D="${BACKUP_DIR:-$(dirname "$0")/../backups}/$(date +%F)"; mkdir -p "$D"; chmod 700 "$D"
for ip in "$@"; do
  curl -s -m15 -o "$D/$ip.dmp" "http://$ip/dl"
  for r in 1 2 3; do curl -s -m8 "http://$ip/cm?cmnd=Rule$r"; echo; done > "$D/$ip.rules.txt"
  echo "$ip -> $D"
done
