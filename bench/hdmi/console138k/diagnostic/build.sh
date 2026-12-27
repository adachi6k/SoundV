#!/bin/bash
# Reproduce the temporary diagnostic images, separately from the release build.
set -euo pipefail
src=$(realpath "${1:?pass the ScreenV fpga/console138k directory}")
mode=${2:-logic}
case "$mode" in logic|status|tone|show) ;; *) echo 'Expected logic, status, tone or show' >&2; exit 2;; esac
scripts=$(realpath "$(dirname "$0")")
out=build/console138k-"$mode"
mkdir -p "$out"
cd "$out"
cp "$src"/{board.sv,tmds.sv,board.cst} .
cp ../console138k/{demo.sv,tx.v,panel.bin,fw.hex} .
cp "$scripts"/{board.sdc,gowin.tcl} .
memories='*/*idskid.mem'
if [[ "$mode" == tone || "$mode" == show ]]; then memories+=' */*sbuf_id_icode.mem */*rf */commands */samples'; fi
yosys -qp "read_rtlil ../console138k/sound.il; proc; opt; memory_collect; memory_map $memories; pmuxtree; opt; setundef -zero; write_verilog -noattr sound.v"
python3 "$scripts/generate.py" "$mode"
# Deliberately fail on source drift, including changes in generated net names.
sha256sum -c "$scripts/$mode.sha256"
if [[ ${3:-} == --generate-only ]]; then exit 0; fi
export QT_QPA_PLATFORM=offscreen XDG_CACHE_HOME=$PWD/cache XDG_CONFIG_HOME=$PWD/config XDG_RUNTIME_DIR=$PWD/run
mkdir -p -m700 cache config run
"${GW_SH:-/opt/gowin_edu/IDE/bin/gw_sh}" gowin.tcl >gw.log 2>&1
python3 "$scripts/../package.py" . --diagnostic
