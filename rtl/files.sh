#!/bin/bash
# Populate files, flags and top for the fixed-latency LM target.
set -eu
rtl=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
lm=${LM:-$rtl/../../LM}
if [[ -z ${LM:-} && ! -d $lm && -d $rtl/../../ScreenV/external/LM ]]; then
    # Reuse an existing checkout in older demo workspaces.
    lm=$rtl/../../ScreenV/external/LM
fi
lm=$(realpath -m "$lm")
board=$lm/target/tangnano9k
flags="-DSYNTHESIS -I$lm/src"
top=$rtl/lm/direct.sv

soundv_sources() {
    local variant=$1 out=$2 name file path local_dir
    if [[ ! -r $board/rtl.f && -f $lm/src/LM.sv && $variant == small4 ]]; then
        # The public package ships the direct CPU, without the 9K board files.
        local gen=$out/public
        mkdir -p "$gen"
        python3 "$rtl/lm/zmmul.py" "$lm/src" "$gen" >"$gen/replacements.txt"
        flags+=" -I$rtl/lm/public"
        files=("$lm"/src/{LM,btb,ifu,storebuf,lsu,reservation_monitor,amo_unit,alu,bitmanip}.sv
               "$gen/csr.sv" "$rtl/lm/no_div.sv"
               "$lm"/src/{rf_2r2w,lmdffe,lm_compare32,mlu}.sv "$gen/rvdasm.sv" "$lm/src/rvt.sv")
        return
    fi
    if [[ ! -r $board/rtl.f ]]; then
        echo "Missing $board/rtl.f. Set LM to the Goma LM checkout." >&2
        return 1
    fi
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
                python3 "$rtl/lm/zmmul.py" "$lm/src" "$out" > "$out/replacements.txt"
                while read -r name file; do
                    override[$name]=$file
                done < "$out/replacements.txt"
            fi
            ;;
    esac
    files=()
    while read -r path; do
        name=${path##*/}
        files+=("${override[$name]:-$board/$path}")
        [[ $path != ../../src/obi_xbar.sv ]] || break
    done < <(grep -E '^[^/ ].*\.sv$' "$board/rtl.f")
    for path in "${files[@]}" "$top" "$rtl/soundv.sv"; do
        if [[ ! -r $path ]]; then
            echo "Missing RTL source: $path. Check the LM revision." >&2
            return 1
        fi
    done
}

# Standalone invocation writes a Verilator-compatible absolute file list.
if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
    dest=$(realpath -m "${1:-build/rtl}")
    soundv_sources small4 "$dest/small4"
    printf '%s\n' $flags "${files[@]}" "$top" "$rtl/soundv.sv" >"$dest/soundv.f"
fi
