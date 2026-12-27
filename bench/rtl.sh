#!/bin/bash
set -eu
lm=$(realpath "${LM:-../ScreenV/external/LM}")
board=$lm/target/tangnano9k
variant=${2:-obi}
out=build
flags="-DSYNTHESIS -I$lm/src"
top=bench/core.sv
case "$variant" in
    obi) ;;
    raw|direct|zmmul|hier|wb|fetch|minimalcsr|small|small4|fetch4|dual4|small4e)
        top=bench/direct.sv
        out=build/$variant
        flags+=" -DDIRECT"
        if [[ $variant == raw ]]; then flags+=" -DRAW"; fi ;;
    *) exit 2 ;;
esac
mkdir -p "$out"
declare -A override=()
case "$variant" in
    zmmul|wb|fetch|minimalcsr|small|small4|fetch4|dual4|small4e)
        if [[ $variant == small4e ]]; then flags+=" -DRV32E"; fi
        if [[ $variant == small4 && -f $lm/target/local_zmmul/direct.sv ]]; then
            local_dir=$lm/target/local_zmmul
            top=$local_dir/direct.sv
            flags+=" -DLM_LOCAL_ZMMUL"
            override[dvu.sv]=$local_dir/no_div.sv
            override[rf_2r2w_multiport.sv]=$local_dir/rf_2r1w.sv
        else
            python3 bench/zmmul.py "$lm/src" "$out" > "$out/replacements.txt"
            while read -r name file; do
                override[$name]=$file
            done < "$out/replacements.txt"
        fi
        if [[ -v override[rf_2r2w_multiport.sv] ]]; then flags+=" -DONE_WB"; fi ;;
esac
files=("$lm/vendor/pulp-platform/riscv-dbg/src/dm_pkg.sv")
while read -r path; do
    name=${path##*/}
    files+=("${override[$name]:-$board/$path}")
    [[ $path != ../../src/obi_xbar.sv ]] || break
done < <(grep -E '^[^/ ].*\.sv$' "$board/rtl.f")
if [[ $variant == obi ]]; then files+=("$lm/src/obi_cut.sv" "$lm/src/lm_obi_atomic_region_contract.sv" "$lm/src/LM_obi_wrapper.sv"); fi
files+=("$top")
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
    yosys -p "read_rtlil $out/core.il; $prep synth_gowin $opts -top core -json $out/core.json; stat" > "$out/synth.log"
    tail -32 "$out/synth.log" ;;
hdmi-il)
    "${SLANG_YOSYS:-$HOME/oss-cad-suite/bin/yosys}" -m slang -p "read_slang --top sound --single-unit --allow-use-before-declare -DSOUND_27MHZ $flags ${files[*]} bench/screenv/sound.sv; write_rtlil ${HDMI_OUT}/sound.il" >"$HDMI_OUT/elab.log" ;;
hdmi-sim)
    verilator --cc --exe --build -j 4 -Wno-fatal -Wno-WIDTH -Wno-CASEINCOMPLETE --Mdir build/hdmi/obj --top demo -GFRAMES=2 -DSOUND_27MHZ $flags "${files[@]}" bench/screenv/sound.sv bench/hdmi/demo.sv build/hdmi/tx.v bench/hdmi/serializer.sv "$PWD/bench/hdmi/test.cpp" ;;
sound-area)
    mkdir -p build/screen
    "${SLANG_YOSYS:-$HOME/oss-cad-suite/bin/yosys}" -m slang -p "read_slang --top sound --single-unit --allow-use-before-declare $flags ${files[*]} bench/screenv/sound.sv; write_rtlil build/screen/sound.il" >build/screen/elab.log
    yosys -p "read_rtlil build/screen/sound.il; synth_gowin -top sound -json build/screen/sound.json; stat" >build/screen/synth.log
    tail -32 build/screen/synth.log ;;
game)
    verilator --cc --exe --build -j 4 -Wno-fatal --Mdir build/game/obj --top sound -DGAME_TEST -DSOUND_27MHZ $flags "${files[@]}" bench/screenv/sound.sv "$PWD/bench/game/test.cpp" "$PWD/build/game/reference.o" ;;
sound)
    verilator -DSOUND_SIM --cc --exe --build -j 4 -Wno-fatal --Mdir build/screen/sound-obj --top sound $flags "${files[@]}" bench/screenv/sound.sv "$PWD/bench/screenv/profile.cpp" ;;
sim)
    verilator --binary -j 4 -Wno-fatal --Mdir "$out/obj" --top tb $flags "${files[@]}" bench/tb.sv ;;
*) exit 2 ;;
esac
