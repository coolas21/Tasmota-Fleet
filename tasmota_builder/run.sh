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
# Flash mode: option "flash" = a device name -> write out/<name>.factory.bin to a chip on USB, then stop.
FLASH=$(jq -r '.flash // ""' /data/options.json 2>/dev/null)
if [ -n "$FLASH" ]; then
  PORT=$(jq -r '.flash_port // ""' /data/options.json 2>/dev/null)
  [ -n "$PORT" ] || PORT=$(ls /dev/ttyUSB* /dev/ttyACM* 2>/dev/null | head -1)
  F=$B/out/$FLASH.factory.bin
  echo "flash $FLASH on [$PORT] $(date -Is)" > $ST
  ls -la /dev/ttyUSB* /dev/ttyACM* >> $ST 2>&1
  if [ -z "$PORT" ] || [ ! -f "$F" ]; then echo "FAIL flash (no port or no $F)" >> $ST; exit 1; fi
  if python -m esptool --port "$PORT" --baud 460800 erase_flash >> $ST 2>&1 && \
     python -m esptool --port "$PORT" --baud 460800 write_flash 0x0 "$F" >> $ST 2>&1; then
    echo "ok flashed $FLASH" >> $ST
  else
    echo "FAIL flash (see above; if it can't connect, hold BOOT while plugging in)" >> $ST
  fi
  echo "done $(date -Is)" >> $ST
  exit 0
fi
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
      [ -f build_output/firmware/$env.factory.bin ] && cp build_output/firmware/$env.factory.bin $B/out/$n.factory.bin
    fi
    echo "ok $n -> $out $(date +%T)" >> $ST
  else
    echo "FAIL $n (see logs/$n.log)" >> $ST
  fi
done
git checkout -- tasmota/user_config_override.h 2>/dev/null
chmod 600 $B/out/*.bin* 2>/dev/null
echo "done $(date -Is)" >> $ST
