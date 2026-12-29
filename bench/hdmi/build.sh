#!/bin/bash
set -eu
out=build/hdmi
src=bench/hdmi
board=$src
name=soundv
if [[ $1 == console138k* ]]; then
    board=$src/console138k
    out=build/console138k
    name=soundv-console138k-C
fi
mkdir -p "$out"
tx="${SCREENV:-../ScreenV}/external/V9968_Cartridge/fpga/V9968_Cartridge_TangNano20K/src/hdmi_tx/src/hdmi_tx_gw_patched.vhd"
# GHDL synth cannot override real generics on the command line.
sed -E '/^[[:space:]]*CLOCK_FREQUENCY[[:space:]]*:/s/:= 25.200;/:= 27.000;/; /^[[:space:]]*AUDIO_FREQUENCY[[:space:]]*:/s/:= 44.1;/:= 48.0;/' "$tx" > "$out/tx.vhd"
"${GHDL:-$HOME/oss-cad-suite/bin/ghdl}" synth --std=08 -fsynopsys --out=verilog -gVIDEO_CODE=2 "$out/tx.vhd" -e hdmi_tx >"$out/tx.v" 2>"$out/ghdl.log"
python3 "$src/assets.py" "$out"
if [[ $1 == console138k* ]]; then
    # GW5A OSER10 has no GSREN or LSREN parameters.
    sed -i '/^  OSER10 #(/,+2c\  OSER10' "$out/tx.v"
    test "$(grep -c '^  OSER10$' "$out/tx.v")" = 4
fi
if [[ $1 == test ]]; then
    bash bench/rtl.sh hdmi-sim small4
    "$out/obj/Vdemo"
    python3 "$src/check.py"
    python3 "$src/preview.py"
    exit
fi
HDMI_OUT="$out" bash bench/rtl.sh hdmi-il small4
if [[ $1 != console138k* ]]; then
    "${GOWIN_PLL:-$HOME/oss-cad-suite/bin/gowin_pll}" -i 27 -o 135 -f "$out/pll.v"
fi
# Preserve the register file's Gowin forwarding request in the board RTL.
yosys -p "read_rtlil $out/sound.il; proc; opt; memory_collect;
    setattr -unset src -unset full_case -unset parallel_case -unset syn_keep;
    setattr -mod -unset src -unset top;
    write_verilog $out/sound.v" >"$out/export.log"
grep -q 'syn_ramstyle = "rw_check"' "$out/sound.v"
cp "$board"/{board.v,board.cst,board.sdc,gowin.tcl} "$out/"
sed 's/build\/hdmi\///g' "$src/demo.sv" >"$out/demo.sv"
if [[ $1 == console138k-test ]]; then
    bash "$board/serial.sh"
    verilator --cc --exe --build -j 4 -Wno-fatal -Wno-WIDTH -Wno-CASEINCOMPLETE \
        --Mdir "$out/obj" --top demo -GFRAMES=2 "$out"/{sound.v,tx.v,demo.sv} \
        "$src/serializer.sv" "$PWD/$src/test.cpp"
    (cd "$out" && ./obj/Vdemo .)
    python3 "$src/check.py" "$out"
    python3 "$src/preview.py" "$out"
    exit
fi
cd "$out"
export QT_QPA_PLATFORM=offscreen XDG_CACHE_HOME=$PWD/cache XDG_CONFIG_HOME=$PWD/config XDG_RUNTIME_DIR=$PWD/run
mkdir -p -m700 "$XDG_RUNTIME_DIR" "$XDG_CACHE_HOME" "$XDG_CONFIG_HOME"
rm -f "$name.fs" impl/pnr/project.fs
"${GW_SH:-/opt/gowin_edu/IDE/bin/gw_sh}" gowin.tcl >gw.log 2>&1 || { tail -20 gw.log; exit 1; }
test -s impl/pnr/project.fs || { tail -20 gw.log; exit 1; }
if [[ $1 == console138k ]]; then
    python3 ../../bench/hdmi/console138k/package.py .
else
    cp impl/pnr/project.fs "$name.fs"
fi
tail -10 gw.log
