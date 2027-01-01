#!/bin/bash
# Prove that the audio build works with just the published CPU and Small RTL.
set -euo pipefail
source rtl/files.sh
sandbox=$(mktemp -d "$PWD/build/standalone.XXXXXX")
mkdir -p "$sandbox/lm/target"
cp -R "$lm/src" "$sandbox/lm/"
cp -R "$lm/target/small" "$sandbox/lm/target/"
cp -R "$rtl" "$sandbox/"
cd "$sandbox"
export LM="$PWD/lm"
bash rtl/files.sh out
verilator --lint-only --top soundv -f out/soundv.f
verilator --lint-only --top soundv "-GSMALL_DSP=1'b0" -f out/soundv.f
if grep -Eq '/(vendor|bench|legacy|fpga_common)/' out/soundv.f; then
    echo "Unexpected dependency in standalone file list" >&2
    exit 1
fi
echo "PASS standalone RTL with only LM src/ and target/small/"

# A cached LM without the Gowin read-after-write attribute must not be used.
sed -i '/syn_ramstyle.*rw_check/s/[(][*].*[*][)]//' lm/src/rf_2r1w.sv
if bash rtl/files.sh stale 2>stale.log; then
    echo "Accepted a register file without Gowin rw_check" >&2
    exit 1
fi
grep -q rw_check stale.log
echo "PASS reject missing Gowin rw_check"
