#!/bin/bash
# Tasmota Builder: one firmware per device file in /share/tasmota_build/devices/<name>.h
# The first line of each file says which build to use:  // ENV: tasmota | tasmota32 | tasmota32c3
# Option "only": comma-separated device names to build (empty = all).
B=/share/tasmota_build
export PLATFORMIO_CORE_DIR=$B/pio          # toolchains cached between runs
VER=$(tr -d ' \n' < $B/version 2>/dev/null); VER=${VER:-v16.1.0}
ONLY=$(jq -r '.only // ""' /data/options.json 2>/dev/null)
ST=$B/out/status.txt
mkdir -p $B/out $B/logs
echo "start $(date -Is) $VER only=[$ONLY]" > $ST
if [ ! -d $B/src/.git ]; then
  git clone --depth 1 --branch "$VER" https://github.com/arendst/Tasmota.git $B/src >> $ST 2>&1 || { echo "FAIL clone" >> $ST; exit 1; }
fi
cd $B/src
if [ "$(git describe --tags 2>/dev/null)" != "$VER" ]; then
  git fetch --depth 1 origin tag "$VER" >> $ST 2>&1 && git checkout -f "$VER" >> $ST 2>&1 || { echo "FAIL checkout $VER" >> $ST; exit 1; }
fi
for f in $B/devices/*.h; do
  [ -e "$f" ] || continue
  n=$(basename "$f" .h)
  if [ -n "$ONLY" ] && [[ ",$ONLY," != *",$n,"* ]]; then continue; fi
  env=$(sed -n 's#^// ENV: *\([a-z0-9]*\).*#\1#p' "$f" | head -1)
  [ -n "$env" ] || { echo "FAIL $n (no ENV line)" >> $ST; continue; }
  echo "building $n ($env) $(date +%T)" >> $ST
  cp "$f" tasmota/user_config_override.h
  rm -f build_output/firmware/$env.bin build_output/firmware/$env.bin.gz
  if pio run -e "$env" > $B/logs/$n.log 2>&1; then
    if [ -f build_output/firmware/$env.bin.gz ] && [[ $env != tasmota32* ]]; then
      cp build_output/firmware/$env.bin.gz $B/out/$n.bin.gz; out=$n.bin.gz
    else
      cp build_output/firmware/$env.bin $B/out/$n.bin; out=$n.bin
    fi
    echo "ok $n -> $out $(date +%T)" >> $ST
  else
    echo "FAIL $n (see logs/$n.log)" >> $ST
  fi
done
git checkout -- tasmota/user_config_override.h 2>/dev/null
chmod 600 $B/out/*.bin* 2>/dev/null
echo "done $(date -Is)" >> $ST
