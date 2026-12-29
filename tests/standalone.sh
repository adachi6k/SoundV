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
if grep -Eq '/(vendor|bench|legacy|fpga_common)/' out/soundv.f; then
    echo "Unexpected dependency in standalone file list" >&2
    exit 1
fi
echo "PASS standalone RTL with only LM src/ and target/small/"
