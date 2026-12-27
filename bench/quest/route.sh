#!/bin/bash
set -eu
cd build/quest
export PROBE_VG=$PWD/run-out/impl/gwsynthesis/screenv_board.vg
export SCREENV_BOARD=1 SCREENV_JTAG=0 SCREENV_F310=0 REV=C
export PLACE_OPTION=${1:0:1} ROUTE_OPTION=${1:1:1} REPLICATE_RESOURCES=${1:2:1}
mkdir -p route-$1
cd route-$1
export QT_QPA_PLATFORM=offscreen XDG_CACHE_HOME=$PWD/cache XDG_CONFIG_HOME=$PWD/config XDG_RUNTIME_DIR=$PWD/run
mkdir -p -m700 cache config run
"${GW_SH:-/opt/gowin_edu/IDE/bin/gw_sh}" ../fpga/console138k/probe.tcl >gw.log 2>&1
cd ../../..
python3 bench/hdmi/console138k/package.py "build/quest/route-$1" --quest
