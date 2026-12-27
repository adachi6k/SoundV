#!/bin/bash
set -eu
case "${1:-music}" in
    music) cd build/music; profile=--diagnostic ;;
    loader) cd build/loader; profile=--loader ;;
    *) exit 2 ;;
esac
export QT_QPA_PLATFORM=offscreen XDG_CACHE_HOME=$PWD/cache XDG_CONFIG_HOME=$PWD/config XDG_RUNTIME_DIR=$PWD/run
mkdir -p -m700 cache config run
"${GW_SH:-/opt/gowin_edu/IDE/bin/gw_sh}" gowin.tcl >gw.log 2>&1
python3 ../../bench/hdmi/console138k/package.py . "$profile"
