#!/bin/bash
# Run from the SoundV root. Each comparison has its own output directory.
set -euo pipefail
source rtl/files.sh
old=1c239e2ea5e5cc8a99eb4f16a6688763c370ccc6
test "$(git rev-parse 'v0.1.1^{commit}')" = "$old"
git diff --quiet HEAD -- rtl LICENSE src bench/gowin || {
    echo 'Commit the inputs before recording release measurements.' >&2
    exit 1
}
MORTY=$(command -v "${MORTY:-morty}")
MORTY=$(realpath "$MORTY")
export MORTY
test "$("$MORTY" --version)" = 'morty 0.9.0'
make package standard-image
out=$(mktemp -d "$PWD/build/gowin.XXXXXXXX")
echo "Comparison directory $out"
git rev-parse HEAD >"$out/COMMIT"
echo "$old" >"$out/BASELINE"
mkdir "$out/baseline"
git archive "$old" rtl LICENSE | tar -x -C "$out/baseline"
(
    cd "$out/baseline"
    export LM=${LM_OLD:-}
    bash rtl/setup.sh
    bash rtl/package.sh
)
route() {
    local profile=$1 dir file flags
    dir="$out/$profile"
    mkdir "$dir"
    cp bench/gowin/{shell.cst,shell.sdc,run.tcl} "$dir/"
    file=build/release/soundv.sv
    case $profile in
        default32) flags= ;;
        old) file="$out/baseline/build/release/soundv.sv"; flags= ;;
        small16) flags=',.SMALL_DSP(0),.RAM_KIB(16)' ;;
        dsp16) flags=',.SMALL_DSP(1),.RAM_KIB(16)' ;;
        dsp32) flags=',.SMALL_DSP(1),.RAM_KIB(32)' ;;
    esac
    sed "s/@OPTIONS@/$flags/" bench/gowin/shell.sv.in >"$dir/shell.sv"
    cp "$file" "$dir/soundv.sv"
    (
        cd "$dir"
        echo "Routing $profile"
        mkdir -m 700 cache config run
        export XDG_CACHE_HOME=$PWD/cache XDG_CONFIG_HOME=$PWD/config
        export XDG_RUNTIME_DIR=$PWD/run QT_QPA_PLATFORM=offscreen
        "${GW_SH:-gw_sh}" run.tcl >gw.log 2>&1
        (sha256sum soundv.sv shell.sv shell.sdc shell.cst run.tcl gw.log \
            impl/pnr/shell.rpt.txt impl/pnr/shell_tr_content.html) >SHA256SUMS
    )
}
pids=()
for profile in old small16 dsp16 dsp32 default32; do
    if [[ ${PARALLEL:-0} == 1 ]]; then
        route "$profile" &
        pids+=("$!")
    else
        route "$profile"
    fi
done
failed=0
for pid in "${pids[@]}"; do
    wait "$pid" || failed=1
done
test "$failed" = 0
python3 -B bench/gowin/report.py "$out"
python3 -B bench/gowin/bundle.py "$out"
