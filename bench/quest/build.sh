#!/bin/bash
set -eu
: "${CONSOLE_ROOT:?ScreenV release root required}"
mkdir -p build/quest
python3 bench/quest/prepare.py "$CONSOLE_ROOT"
python3 bench/quest/art.py >build/quest/assets.h
root=$PWD
cd build/quest
make -f fpga/console138k/board.mk BUILD=run-out "$PWD/run-out/overlay/.ready-clip-480p"
cross=${CROSS:-riscv64-unknown-elf-}
"${cross}gcc" -march=rv32im -mabi=ilp32 -mno-relax -msmall-data-limit=0 -Os -Wall -Wextra -Werror -Wno-unused-function -ffreestanding -nostdlib -I. -Isim -I"$root/src" -T sim/ram.ld sim/start.S "$root/bench/quest/main.c" -o run-out/quest.elf
"${cross}size" run-out/quest.elf
"${cross}objcopy" -O verilog --verilog-data-width=4 --change-addresses=-0x20000000 run-out/quest.elf run-out/demo-poll.hex
if [[ ${1:-} == --inputs-only ]]; then exit 0; fi
cd run-out
export QT_QPA_PLATFORM=offscreen XDG_CACHE_HOME=$PWD/cache XDG_CONFIG_HOME=$PWD/config XDG_RUNTIME_DIR=$PWD/run
mkdir -p -m700 cache config run
export SCREENV_BOARD=1 SCREENV_JTAG=0 SCREENV_F310=0 TUNED=1 REV=C PNR=1 PLACE_OPTION=2 ROUTE_OPTION=2 REPLICATE_RESOURCES=0
"${GW_SH:-/opt/gowin_edu/IDE/bin/gw_sh}" ../fpga/console138k/probe.tcl >gw.log 2>&1
