#!/bin/bash
set -eu
source rtl/files.sh
# Yosys interprets Gowin's forwarding request as an unavailable RAM type.
# Limit the exception to this value, in memory, before synth_gowin only.
yosys_ram_fix='setattr -unset syn_ramstyle a:syn_ramstyle=rw_check;'

variant=${2:-obi}
out=build
top=bench/legacy/direct.sv
case "$variant" in
    obi) top=bench/core.sv ;;
    raw|direct|zmmul|hier|wb|fetch|minimalcsr|small|small4|fetch4|dual4|small4e)
        out=build/$variant
        flags+=" -DDIRECT"
        if [[ $variant == raw ]]; then flags+=" -DRAW"; fi ;;
    *) exit 2 ;;
esac
mkdir -p "$out"
if [[ $variant == small4 && ! -f $lm/target/tangnano9k/rtl.f ]]; then
    soundv_sources
elif [[ $variant == obi && -f $lm/filelists/lm_obi_debug.f ]]; then
    # Reference CPU only. Debug is disabled, but the wrapper uses dm types.
    files=("$lm/vendor/pulp-platform/riscv-dbg/src/dm_pkg.sv")
    while read -r path; do
        [[ $path == src/*.sv ]] && files+=("$lm/$path")
    done < "$lm/filelists/lm_obi_debug.f"
    files+=("$top")
else
    # Historical area experiments require the development tree explicitly.
    board=$lm/target/tangnano9k
    source bench/legacy/files.sh
    legacy_sources "$variant" "$out"
    if [[ $variant == obi ]]; then
        files=("$lm/vendor/pulp-platform/riscv-dbg/src/dm_pkg.sv" "${files[@]}"
               "$lm/src/obi_cut.sv" "$lm/src/lm_obi_atomic_region_contract.sv"
               "$lm/src/LM_obi_wrapper.sv")
    fi
    files+=("$top")
fi
if [[ $variant == wb || $variant == small || $variant == small4 || $variant == small4e ]]; then
    flags+=" -DONE_WB"
fi
case "$1" in
    sound|game|hdmi-sim) files+=("$rtl/soundv.sv" bench/screenv/sound.sv) ;;
    sound-area|hdmi-il) files+=("$rtl/soundv.sv") ;;
esac
case "$1" in
synth)
    opts=
    prep=
    if [[ $variant == hier ]]; then
        flags+=" --keep-hierarchy"
        opts="-noflatten -noiopads"
        # Preserve only the functional units. Avoid mapping IO cells at
        # every boundary and propagate constants across those boundaries.
        prep='hierarchy -top core; proc; setattr -mod -set keep_hierarchy 1 csr$* ifu$* dvu$* mlu$* rf_2r2w$* lsu$* alu$* rvt$* rvdasm$*; flatten; opt; opt_hier; opt; opt_hier; opt;'
    fi
    "${SLANG_YOSYS:-$HOME/oss-cad-suite/bin/yosys}" -m slang -p "read_slang --top core --single-unit --allow-use-before-declare $flags ${files[*]}; write_rtlil $out/core.il" > "$out/elab.log"
    yosys -p "read_rtlil $out/core.il; $yosys_ram_fix $prep synth_gowin $opts -top core -json $out/core.json; stat" > "$out/synth.log"
    tail -32 "$out/synth.log" ;;
hdmi-il)
    "${SLANG_YOSYS:-$HOME/oss-cad-suite/bin/yosys}" -m slang -p "read_slang --top soundv --single-unit --allow-use-before-declare -G CLOCK_KHZ=27000 -G RAM_KIB=16 $flags ${files[*]}; rename soundv sound; write_rtlil ${HDMI_OUT}/sound.il" >"$HDMI_OUT/elab.log" ;;
hdmi-sim)
    verilator --cc --exe --build -j 4 -Wno-fatal -Wno-WIDTH -Wno-CASEINCOMPLETE --Mdir build/hdmi/obj --top demo -GFRAMES=2 $flags "${files[@]}" bench/hdmi/demo.sv build/hdmi/tx.v bench/hdmi/serializer.sv "$PWD/bench/hdmi/test.cpp" ;;
sound-area)
    khz=${CLOCK_KHZ:-50000}
    if ! [[ $khz =~ ^[1-9][0-9]{1,4}$ ]] || ((khz < 48 || khz > 65536)); then
        echo "CLOCK_KHZ must be an integer from 48 to 65536" >&2
        exit 1
    fi
    dsp=${SMALL_DSP:-1}
    case "$dsp" in
        0) area=build/screen-small ;;
        1) area=build/screen ;;
        *) echo "SMALL_DSP must be 0 or 1" >&2; exit 1 ;;
    esac
    kib=${RAM_KIB:-32}
    case "$kib" in
        16) ;;
        32) area=$area-32 ;;
        *) echo "RAM_KIB must be 16 or 32" >&2; exit 1 ;;
    esac
    echo "SoundV SystemVerilog GW1N synthesis at CLOCK_KHZ=$khz SMALL_DSP=$dsp RAM_KIB=$kib"
    mkdir -p $area
    "${SLANG_YOSYS:-$HOME/oss-cad-suite/bin/yosys}" -m slang -p "read_slang --top soundv --single-unit --allow-use-before-declare -G CLOCK_KHZ=$khz -G SMALL_DSP=$dsp -G RAM_KIB=$kib $flags ${files[*]}; write_rtlil $area/sound.il" >$area/elab.log
    yosys -p "read_rtlil $area/sound.il; $yosys_ram_fix synth_gowin -top soundv -json $area/sound.json; stat" >$area/synth.log
    tail -32 $area/synth.log ;;
game)
    verilator --cc --exe --build -j 4 -Wno-fatal --Mdir build/game/obj --top sound -DGAME_TEST $flags "${files[@]}" "$PWD/bench/game/test.cpp" "$PWD/build/game/reference.o" ;;
sound)
    verilator -DSOUND_SIM --cc --exe --build -j 4 -Wno-fatal --Mdir build/screen/sound-obj --top sound $flags "${files[@]}" "$PWD/bench/screenv/profile.cpp" ;;
sim)
    verilator --binary -j 4 -Wno-fatal --Mdir "$out/obj" --top tb $flags "${files[@]}" bench/tb.sv ;;
*) exit 2 ;;
esac
