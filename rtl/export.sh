#!/bin/bash
# Build a single, fixed-clock Verilog module for hosts that have their own LM.
set -eu
source "$(dirname "$0")/files.sh"
dest=$(realpath -m "${1:-build/rtl}")
khz=${CLOCK_KHZ:-50000}
if ! [[ $khz =~ ^[1-9][0-9]{1,4}$ ]] || ((khz < 48 || khz > 65536)); then
    echo "CLOCK_KHZ must be an integer from 48 to 65536" >&2
    exit 1
fi
soundv_sources
mkdir -p "$dest"
(
    cd "$dest"
    "${SLANG_YOSYS:-$HOME/oss-cad-suite/bin/yosys}" -m slang -p \
        "read_slang --top soundv --single-unit --allow-use-before-declare -G CLOCK_KHZ=$khz $flags ${files[*]} $rtl/soundv.sv; write_rtlil soundv.il" >elab.log
    # Only the one-entry skid buffer needs expansion. Preserve the RF,
    # instruction queue and FIFOs so downstream synthesis can infer LUT RAM.
    yosys -p 'read_rtlil soundv.il; proc; opt; memory_collect; memory_map */*idskid.mem; pmuxtree; opt; bwmuxmap; setundef -zero; write_verilog -noattr soundv.v' >export.log
)
echo "SoundV ($khz kHz) -> $dest/soundv.v"
